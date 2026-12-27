import unittest

from scripts.ticket_group_order import CASES, elapsed, stats


class GroupOrderTests(unittest.TestCase):
    def test_retain_negative_and_zero(self):
        rows = [dict(case=k, times=[dict(first="reference", full=10, selected=5),
                                   dict(first="selected", full=20, selected=25)]) for k in CASES]
        result = stats(rows)
        self.assertEqual(result["fasterBoth"], 0)
        self.assertEqual(result["medianCombinedPercent"], 0)
        self.assertEqual(result["pairedDifferenceMedianPoints"], -75)
        self.assertEqual(result["selectedFirstMedian"], -25)

    def test_block_duplicates_and_missing(self):
        for rows in ([], [dict(case=CASES[0])] * 8):
            with self.assertRaisesRegex(Exception, "Incomplete series"):
                stats(rows)

    def test_elapsed(self):
        self.assertEqual(elapsed(dict(start=2, end=3, elapsed=1)), 1)
        for t in (0, 2, float("nan")):
            with self.assertRaisesRegex(Exception, "Inconsistent"):
                elapsed(dict(start=2, end=3, elapsed=t))
