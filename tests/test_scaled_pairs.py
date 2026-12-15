import unittest

from scripts.report_scale_rounds import category_rows, common_rows, report
from scripts.single_node_scale import estimate
from scripts.summarize_scaled_pairs import aggregate, describe


def example(rep=1, case="missing-rule", reduction=20):
    common = {
        "seconds": 100,
        "tp": 1,
        "tn": 47,
        "fp": 0,
        "fn": 0,
        "wrongDirection": 0,
        "over": 0,
        "under": 1,
        "untested": 0,
        "attempts": 83,
        "controls": 415,
    }
    return {
        "application": "teastore",
        "round": rep,
        "profile": "small",
        "case": case,
        "full": common,
        "change": {**common, "tn": 20, "untested": 27, "attempts": 56, "controls": 280},
        "reductionPct": reduction,
        "probeReductionPct": 100 * (1 - 56 / 83),
    }


class ScaledPairs(unittest.TestCase):
    def test_missing_and_duplicates(self):
        row = example()
        with self.assertRaises(ValueError):
            aggregate([row, row])
        p = aggregate([row])["small"]
        self.assertIsNone(p["medianOfCaseMediansPct"])
        self.assertEqual(p["applications"]["online-boutique"]["pairs"], 0)
        self.assertEqual(p["all"]["change"]["tn"], 20)
        self.assertEqual(p["all"]["change"]["untested"], 27)

    def test_recall_loss_and_negative_reduction(self):
        row = example(reduction=-10)
        row["change"].update(tp=0, fn=1, under=0)
        result = describe([row])
        self.assertEqual(result["recallLoss"], 1)
        self.assertIsNone(result["change"]["precision"])
        self.assertEqual(result["slowerPairs"], 1)
        self.assertEqual(result["medianTimeReductionPct"], -10)

    def test_pair_median_not_ratio_of_totals(self):
        rows = [example(i + 1, reduction=r) for i, r in enumerate([12, 1, 9, 8, 100])]
        p = aggregate(rows)["small"]
        self.assertEqual(
            p["cases"]["teastore/missing-rule"]["medianTimeReductionPct"], 9
        )
        self.assertEqual(p["completeFiveRoundCases"], 1)
        self.assertIsNone(p["medianOfCaseMediansPct"])

    def test_common_rounds_require_same_case_and_app(self):
        row = example()
        for other in (
            example(rep=2),
            example(case="port"),
            dict(row, application="online-boutique"),
        ):
            self.assertEqual(common_rows([row, dict(other, profile="medium")]), [])

    def test_report_weights_cases_equally_across_common_rounds(self):
        rows = [example(rep=4, reduction=99)]
        for rep, case, pct in [(1, "a", 10), (2, "a", 20), (3, "a", 30), (1, "b", 80)]:
            rows.extend(
                [
                    example(rep, case, pct),
                    dict(example(rep, case, pct - 15), profile="medium"),
                ]
            )
        self.assertIn("| TeaStore | 2 | 4 | 50,00% | 35,00% |", report(rows))

    def test_time_saving_uses_paired_differences(self):
        rows = []
        for i, (a, b) in enumerate([(100, 90), (200, 210), (300, 100)], 1):
            row = example(rep=i, reduction=100 * (1 - b / a))
            row["full"]["seconds"] = a
            row["change"]["seconds"] = b
            rows.append(row)
        self.assertIn("| TeaStore | 3 | 200,00 | 100,00 | 10,00 | 1 |", report(rows))

    def test_category_keeps_controls_and_repeated_rounds(self):
        control = example(case="equivalent-peer")
        control["full"].update(tp=0, under=0, tn=48)
        rows = list(category_rows([example(), example(rep=2), control]))
        self.assertEqual(len(rows), 2)
        self.assertIn("| equivalent-peer | 1 | 0 | 0 | 0 | 0 | 0 | 48 |", rows[0])
        self.assertIn("| missing-rule | 2 | 2 | 2 | 0 | 0 | 0 | 94 |", rows[1])

    def test_capacity_counts(self):
        cap = {
            "systemPods": 12,
            "systemRequests": [],
            "allocatable": {"cpu": "8", "memory": "32309408Ki", "pods": "150"},
        }
        for a, n, pods, pairs in [
            ("teastore", 2, 12, 56),
            ("teastore", 6, 32, 356),
            ("online-boutique", 1, 12, 27),
            ("online-boutique", 3, 30, 117),
        ]:
            r = estimate(a, n, cap)
            self.assertEqual(
                (r["applicationPods"], r["primaryAttempts"]), (pods, pairs)
            )
            self.assertFalse(r["exceeds"])
