import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from scripts.audit_local_pilot import diagnose_length, modeled_drift, read, screen


class PilotTests(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1] / "examples/runtime/model-proposals/blocked"
        import json
        self.tam = json.loads(read(root / "inference-request.json")["messages"][-1]["content"])["tam"]
        self.proposal = read(root / "proposal.json")
        self.before = self.proposal["before"]
        self.after = self.proposal["after"]
        self.evidence = {"policySnapshot": {"policies": [self.before], "namespaceLabels": {}},
                         "originalInventory": {w["id"]: [{"labels": w["matchLabels"], "namespace": w["namespace"]}]
                                               for w in self.tam["workloads"]}}

    def test_length_diagnostic_is_separate(self):
        response = {"explanation": "x" * 601, "policy": self.after}
        args = self.tam, {}, self.before, "frontend-to-api", response, self.evidence
        with patch("scripts.audit_local_pilot.candidate", return_value={"after": self.after}):
            self.assertEqual(diagnose_length(*args)["modeledDrift"], [])
            self.assertEqual(screen(*args)["stage"], "invalid")
            self.assertEqual(response["explanation"], "x" * 601)
            response["explanation"] = "x" * 600
            self.assertIsNone(diagnose_length(*args))

    def test_preserves_other_policies(self):
        self.assertEqual(modeled_drift(self.tam, self.evidence, self.before, self.after), [])
        other = deepcopy(self.before)
        other["metadata"]["name"] = "additional-grant"
        other["spec"]["ingress"] = [{}]
        self.evidence["policySnapshot"]["policies"].append(other)
        self.assertEqual(modeled_drift(self.tam, self.evidence, self.before, self.after), ["outsider-to-api"])

    def test_rejects_mixed_replica_labels(self):
        self.evidence["originalInventory"]["frontend"].append({"labels": {}, "namespace": "other"})
        with self.assertRaises(ValueError):
            modeled_drift(self.tam, self.evidence, self.before, self.after)

    def test_response_contract_and_preservation_are_separate(self):
        response = {"explanation": "x" * 601, "policy": self.after}
        args = self.tam, {}, self.before, "frontend-to-api", response, self.evidence
        self.assertEqual(screen(*args)["stage"], "invalid")
        response["explanation"] = "x" * 600
        with patch("netpolguard.remediation.core.context", return_value=(
                {}, self.before, {"classification": "under-permission"})):
            self.assertEqual(screen(*args)["stage"], "prepared")
            response["policy"]["spec"]["ingress"] = []
            result = screen(*args)
            self.assertEqual(result["stage"], "rejected")
            self.assertEqual(result["lost"], ["control-to-api"])
