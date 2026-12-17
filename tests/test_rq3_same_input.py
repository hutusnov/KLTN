import unittest
from pathlib import Path

from netpolguard.documents import load_document
from scripts.replay_rq3_same_input import compare_input, read


ROOT = Path(__file__).resolve().parents[1]


class InputReplayTests(unittest.TestCase):
    def test_archived_results_are_not_new_runtime_runs(self):
        data = read(ROOT / "docs/experiments/rq3-same-input.json")
        self.assertFalse(any(data[k] for k in ("independentEvaluation", "modelExecuted", "runtimeExecuted")))
        history = read(ROOT / "docs/experiments/rq3-history.json")
        for name in ("blocked", "open"):
            row = data["cases"][name]
            refs = {r["method"]: r["bindings"] for r in history["runs"] if r["case"] == name}
            for k in ("tamSha256", "beforeSha256", "oamSha256"):
                self.assertEqual(row["input"][k], refs["model-import"][k])
            self.assertNotEqual(row["input"]["oamSha256"], refs["rule-based"]["oamSha256"])
            self.assertTrue(row["sameAsHistoricalRule"] and row["sameDeclaredGrants"])
            self.assertEqual(row["samePolicy"], name == "open")
            for method, key in (("rule", "rule-based"), ("model", "model-import")):
                self.assertEqual(row[method]["afterSha256"], refs[key]["afterSha256"])
                self.assertEqual(row[method]["grants"], ["control-to-api", "frontend-to-api"])

    def test_substituted_oam_rejected_before_generation(self):
        tam = load_document(ROOT / "examples/runtime/tam.yaml")
        model = read(ROOT / "examples/runtime/model-proposals/blocked/proposal.json")
        rule = dict(model, method="rule-based")
        refs = {m: {k: model[k] for k in ("tamSha256", "beforeSha256", "oamSha256", "afterSha256")}
                for m in ("rule-based", "model-import")}
        with self.assertRaisesRegex(ValueError, "TAM binding mismatch"):
            compare_input(tam, {}, model, rule, refs)
        for workload in tam["workloads"]:
            workload["namespace"] = model["before"]["metadata"]["namespace"]
        with self.assertRaisesRegex(ValueError, "Incorrect source OAM"):
            compare_input(tam, {}, model, rule, refs)
