import json
import unittest

from scripts.replay_partial_inputs import DOCS, replay, study


class PartialInputs(unittest.TestCase):
    def test_replay(self):
        result = study()
        self.assertEqual(result, json.loads((DOCS / "s2-partial-inputs.json").read_text()))
        self.assertFalse(result["runtimeExecuted"])
        cases = result["layouts"]["single"]
        self.assertEqual(cases, result["layouts"]["split"])
        self.assertEqual(cases["complete"]["recall"], 1)
        self.assertFalse(cases["unchanged"]["hasAlert"])
        for profile, label in (("ingress-only", "under-permission"), ("egress-only", "over-permission")):
            row = cases[profile]
            self.assertTrue(row["hasAlert"])
            self.assertEqual(row["recall"], .6)
            self.assertEqual(list(row["missed"].values()), [label, label])

    def test_reference_and_selection_must_agree(self):
        rows = json.loads((DOCS / "synthetic-study-results.json").read_text())
        obs = next(r["comparison"] for r in rows if r["layout"] == "single" and r["case"] == "combined")
        with self.assertRaises(ValueError):
            replay(False, obs, {})
        with self.assertRaises(ValueError):
            replay(False, dict(obs, selectedAttempts=0), obs["referenceDrift"])
