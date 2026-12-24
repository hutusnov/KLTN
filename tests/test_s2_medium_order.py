import csv
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.s2_medium_order import SOURCE, FULL, S2, summarize, verify_clock


class MediumOrder(unittest.TestCase):
    def setUp(self):
        with SOURCE.open(encoding="utf8") as f:
            self.rows = list(csv.DictReader(f))

    def test_replay(self):
        results = list(summarize(self.rows))
        with SOURCE.with_name("order.csv").open(encoding="utf8") as f:
            self.assertEqual(list(csv.DictReader(f)), [
                {k: str(v) if v is not None else "" for k, v in row.items()} for row in results])
        for key in ("fullFirstCount", "s2FirstCount"):
            self.assertEqual(sum(r[key] for r in results), 45)
        self.assertEqual([r["block"] for r in results if r["s2FirstMedianPct"] is None], [2, 10])

    def test_bad_input(self):
        for field, value in (("fullSeconds", "nan"), ("reductionPct", "0"), ("block", "9")):
            with self.assertRaises(ValueError):
                list(summarize([dict(self.rows[0], **{field: value}), *self.rows[1:]]))

    def test_overlap(self):
        order = dict(key=self.rows[0]["case"], round=1, index=0, order=[FULL, S2])
        clocks = [dict(startMonotonic=0, endMonotonic=float(self.rows[0][key]),
                       wallSeconds=float(self.rows[0][key])) for key in ("fullSeconds", "s2Seconds")]
        with patch("scripts.prepare_s2.read", side_effect=[order, *clocks]):
            with self.assertRaisesRegex(ValueError, "Overlapping"):
                verify_clock(self.rows[0], Path("."))
