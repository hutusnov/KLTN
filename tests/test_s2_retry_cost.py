import unittest

from scripts.s2_retry_cost import estimate, F, S


class RetryCostTests(unittest.TestCase):
    def test_full_retry_only_on_no_decision(self):
        rows = [dict(full=100, selected=20, reject=True, first=F),
                dict(full=100, selected=20, reject=False, first=S)]
        result = estimate(rows, 100)
        self.assertEqual(result["retries"], 1)
        self.assertEqual(result["selectedFirst"], 1)
        self.assertEqual(result["combinedSeconds"], 140)
        self.assertEqual(result["branchSavingPct"], 30)
        self.assertEqual(result["withSharedSavingPct"], 20)
        self.assertEqual(result["breakEvenRejectPct"], 20)

    def test_missing_controls(self):
        with self.assertRaises(ValueError):
            estimate([dict(full=30, selected=10, reject=True, first=S)], 10)
