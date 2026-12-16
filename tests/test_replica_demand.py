import unittest

from netpolguard.experiments.runner import full_matrix_demand, resource_preflight
from netpolguard.runtime.core import ValidationError
from scripts.audit_replica_demand import ROOT, load, read, report


class ReplicaDemandTests(unittest.TestCase):
    def test_historical_binding_and_profiles(self):
        data = report()
        self.assertEqual(data, read(ROOT.parent / "docs/experiments/replica-demand.json"))
        old = data["historical"]["originalRecordedVersion"]
        current = data["historical"]["currentOnSameCapacity"]
        self.assertNotEqual(old["tamSha256"], current["tamSha256"])
        self.assertEqual((old["relations"], current["relations"]), (214, 216))
        self.assertEqual((old["preflight"]["podShortfall"], current["preflight"]["podShortfall"]), (33, 35))
        self.assertEqual(len(data["oneAppWithoutSystemOrHeadroom"]), 8)

    def test_reject_insufficient_room_for_replicas(self):
        app, tam, controls = load("teastore", 6)
        limits = dict(memory="32Gi", pods="66")
        nodes = {"items": [{"status": {"conditions": [{"type": "Ready", "status": "True"}],
                                       "allocatable": limits}}]}
        def run():
            return resource_preflight(nodes, {"items": []}, app["items"], tam, 1024, controls=controls)
        result = run()
        self.assertEqual((result["probePods"], result["plannedPodPairs"]), (32, 356))
        self.assertEqual(result["podShortfall"], 1)
        self.assertFalse(result["passed"])
        limits["pods"] = "67"
        self.assertTrue(run()["passed"])
        limits["memory"] = "9647Mi"
        self.assertEqual(run()["memoryShortfallMi"], 1)
        self.assertFalse(run()["passed"])

    def test_renamed_control_and_shared_source(self):
        app, tam, controls = load("online-boutique", 3)
        witness = next(w for w in tam["workloads"] if w["id"] == controls["listenerSource"])
        witness["id"] = controls["listenerSource"] = "custom-listener"
        self.assertEqual(full_matrix_demand(app["items"], tam, controls), (13, 117))
        controls["listenerSource"] = tam["relations"][0]["source"]
        self.assertEqual(full_matrix_demand(app["items"], tam, controls), (12, 117))
        witness["namespace"] = "wrong-namespace"
        with self.assertRaisesRegex(ValidationError, "Missing Deployment"):
            full_matrix_demand(app["items"], tam, controls)
