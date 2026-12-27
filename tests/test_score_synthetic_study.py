from unittest import TestCase

from scripts.score_synthetic_study import DOCS, compare_rows, read


class SyntheticScores(TestCase):
    def setUp(self):
        self.static = read(DOCS / "npguard-synthetic.json")["rows"]
        self.measured = read(DOCS / "synthetic-study-results.json")

    def test_frozen_and_undefined_metrics(self):
        result = compare_rows(self.static, self.measured[::-1])
        self.assertEqual(result, read(DOCS / "synthetic-study-scores.json"))
        self.assertFalse(result["mainEvaluationEligible"])
        for key in ("precision", "recall", "f1"):
            self.assertIsNone(result["byCase"]["unchanged"][key])

    def test_fault_injection(self):
        row, = [r for r in self.measured if r["case"] == "combined" and r["layout"] == "split"]
        drift = row["comparison"]["referenceDrift"]
        del drift["client-alpha-80"]
        drift["client-beta-80"] = "over-permission"
        drift["guest-alpha-81"] = "over-permission"
        result = compare_rows(self.static, self.measured)["allRelations"]
        self.assertEqual([result[k] for k in ("fp", "fn", "wrongDirection")], [1, 1, 1])
        self.assertEqual(result["tp"], 45)

    def test_missing_and_duplicate(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            compare_rows(self.static, self.measured + self.measured[:1])
        with self.assertRaisesRegex(ValueError, "Missing"):
            compare_rows(self.static[:-1], self.measured)
