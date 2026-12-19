import unittest

from scripts.s2_retry_cost import by_target, estimate, F, S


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

    def test_control_cost_is_specific_to_target(self):
        rows = [dict(key=app + "/" + (str(i) if i else "equivalent-peer"),
                     full=100, selected=20 if i else penalty, reject=bool(i), first=S)
                for app, penalty in (("teastore", 20), ("online-boutique", 80))
                for i in range(9)]
        result = by_target(rows)
        self.assertEqual(result["teastore"]["breakEvenRejectPct"], 20)
        self.assertEqual(result["online-boutique"]["breakEvenRejectPct"], 50)
        with self.assertRaises(ValueError):
            by_target(rows[:-1])
        rows[0]["reject"] = True
        with self.assertRaises(ValueError):
            by_target(rows)
