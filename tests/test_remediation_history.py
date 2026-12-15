import unittest
from copy import deepcopy
from pathlib import Path

from scripts.audit_remediation_history import drift, pair, read


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.results = read(Path(__file__).resolve().parents[1] / "docs/experiments/rq3-history.json")
        self.rows = self.results["runs"]

    def test_paired_cases_and_rollback_scope(self):
        self.assertFalse(self.results["independentEvaluation"])
        self.assertEqual(len(self.rows), 6)
        for a, b in (self.rows[:2], self.rows[2:4]):
            self.assertEqual(pair(a, b), self.results["identicalPolicyByCase"][a["case"]])
            self.assertEqual((a["method"], b["method"]), ("rule-based", "model-import"))
            self.assertFalse(a["rollbackProbed"] or b["rollbackProbed"])
        self.assertEqual([x["relations"] for x in self.rows], [3, 3, 3, 3, 21, 27])
        for row in self.rows:
            stages = row["observations"]
            self.assertEqual(stages["before"]["drift"], row["target"])
            self.assertEqual(stages["after"]["matches"], row["relations"])
            self.assertEqual(stages["after"]["drift"], {})
            if row["relations"] > 3:
                self.assertTrue(row["rollbackProbed"])
                self.assertEqual(stages["restored"]["drift"], row["target"])
                self.assertEqual(stages["clean"]["matches"], row["relations"])

    def test_changed_model_input_rejected(self):
        for key in ("beforeSha256", "tamSha256", "oamSha256"):
            b = deepcopy(self.rows[1])
            b["bindings"][key] = "0" * 64
            with self.assertRaises(ValueError):
                pair(self.rows[0], b)

    def test_partial_not_accepted(self):
        with self.assertRaisesRegex(ValueError, "Partial matrix"):
            drift({}, {"strategy": "change-aware"})
