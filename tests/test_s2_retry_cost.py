import unittest

from scripts.s2_retry_cost import verified_costs, by_target, estimate, F, S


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

    def test_verify_shared_components_before_summing(self):
        row = dict(profile="small", round=1, first=0, last=17, pairs=18,
                   baselineSeconds=10, restoredSeconds=30, fullSeconds=100, selectedSeconds=50)
        csv_row = {k: str(v) for k, v in row.items()}
        self.assertEqual(verified_costs([row], [csv_row]), {("small", 1): (100, 50, 40)})
        for bad in ([], [csv_row, csv_row], [dict(csv_row, baselineSeconds="11", restoredSeconds="29")]):
            with self.assertRaises(ValueError):
                verified_costs([row], bad)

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
