import csv
from pathlib import Path
import unittest

from scripts.s2_control_intervals import FULL, S2, observe, timing


class ControlIntervals(unittest.TestCase):
    def setUp(self):
        self.a = dict(startMonotonic=1, endMonotonic=3, wallSeconds=2)
        self.b = dict(startMonotonic=3.5, endMonotonic=8, wallSeconds=4.5)

    def test_gap_and_invalid_times(self):
        self.assertEqual(timing(self.a, self.b), (0.5, 7))
        for bad in [dict(self.b, wallSeconds=1), dict(self.b, endMonotonic=float("inf")), self.a]:
            with self.assertRaises(ValueError):
                timing(self.a, bad)

    def test_reverse_order_and_wrong_exit(self):
        def load(path):
            if path.name == "elapsed.json":
                return self.a if path.parent.name == FULL else self.b
            return {"exit": 0 if path.parent.name == FULL else partial}
        order = dict(key="teastore/equivalent-peer", order=[FULL, S2], index=0, round=1)
        partial = 3
        self.assertIsNone(observe(Path("."), load, order, False, 1)["s2ThenFullSeconds"])
        partial = 0
        with self.assertRaises(ValueError):
            observe(Path("."), load, order, False, 1)

    def test_published_sequences(self):
        with (Path(__file__).resolve().parents[1] / "docs/experiments/s2-control-intervals.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 20)
        for profile in ("small", "medium"):
            seq = [r for r in rows if r["profile"] == profile and r["s2ThenFullSeconds"]]
            self.assertEqual(sorted(int(r["round"]) for r in seq), list(range(1, 6)))
            for r in seq:
                self.assertEqual(r["first"], S2)
                self.assertAlmostEqual(float(r["s2ThenFullSeconds"]),
                                       sum(float(r[k]) for k in ("s2Seconds", "fullSeconds", "gapSeconds")))
