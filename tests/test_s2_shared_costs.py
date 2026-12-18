from pathlib import Path
import csv
import unittest
from unittest.mock import patch

from scripts.s2_shared_costs import BLOCKS, DOCS, interval, reference, validate_shared


class SharedCosts(unittest.TestCase):
    def test_archive_boundaries_and_totals(self):
        with (DOCS / "s2-shared-costs.csv").open(encoding="utf8") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(sum(int(r["pairs"]) for r in rows), 108)
        for i, (row, (n, start, stop)) in enumerate(zip(rows, BLOCKS, strict=True)):
            medium = i >= 6
            self.assertEqual(row["profile"], "medium" if medium else "small")
            self.assertEqual([int(row[k]) for k in ("round", "first", "last", "pairs")],
                             [n, start, stop-1, stop-start])
            refs = reference(n, medium)[start:stop]
            for key, col in (("fullSeconds", "mediumFullSeconds" if medium else "fullSeconds"),
                             ("selectedSeconds", "mediumS2Seconds" if medium else "s2Seconds")):
                self.assertAlmostEqual(float(row[key]), sum(float(r[col]) for r in refs), delta=.00051)

    @patch("scripts.s2_shared_costs.read")
    def test_overlap_or_wrong_elapsed_rejected(self, read):
        read.return_value = dict(startMonotonic=10, endMonotonic=12, wallSeconds=2)
        with self.assertRaises(ValueError):
            interval(Path("stage"), 11)
        read.return_value["wallSeconds"] = 3
        with self.assertRaises(ValueError):
            interval(Path("stage"), 0)

    @patch("scripts.s2_shared_costs.read")
    def test_failed_restoration_rejected(self, read):
        read.side_effect = [{"exit": 0, "elapsed": 4}, {"exitCode": 1, "summary": {}}]
        with self.assertRaises(ValueError):
            validate_shared(Path("restored"), False, 5, set())
