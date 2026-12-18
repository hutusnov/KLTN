import csv
import unittest
from pathlib import Path

from scripts.s2_round_costs import summarize


class RoundCosts(unittest.TestCase):
    def setUp(self):
        path = Path(__file__).resolve().parents[1] / "docs/experiments/s2-shared-costs.csv"
        with path.open(encoding="utf8", newline="") as stream:
            self.rows = list(csv.DictReader(stream))

    def test_split_rounds(self):
        results = list(summarize(self.rows))
        self.assertEqual(len(results), 6)
        self.assertEqual(results[0][-2:], ("79.82", "36.87"))
        self.assertEqual(results[2][-2:], ("79.91", "34.38"))
        self.assertEqual(results[-1][-2:], ("87.71", "33.09"))
        self.assertEqual(list(summarize(reversed(self.rows[-4:]))), results[-1:])

    def test_missing_or_repeated_batch(self):
        for rows in (self.rows[:-1], self.rows + self.rows[-1:]):
            with self.assertRaises(ValueError):
                list(summarize(rows))

    def test_bad_duration(self):
        for value in ("NaN", "0", "-1"):
            with self.assertRaises(ValueError):
                list(summarize([dict(self.rows[0], fullSeconds=value)]))
