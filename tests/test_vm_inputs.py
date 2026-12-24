import unittest

from scripts.multinode_apps import other


class PlacementInputs(unittest.TestCase):
    def test_layouts_and_labels(self):
        for app, rid in (("teastore", "r015"), ("online-boutique", "r017")):
            for mutation in ("extra-peer", "equivalent-peer"):
                for cross in (False, True):
                    with self.subTest(app=app, mutation=mutation, cross=cross):
                        f = other(app, ["a", "b", "c"], cross, mutation=mutation)
                        labels = {k: v for k, v in f["static_labels"].items() if v != "match"}
                        expected = {rid: "over-permission"} if mutation == "extra-peer" else {}
                        self.assertEqual(labels, expected)
                        self.assertIn(rid, f["plan"]["selected"])
                        self.assertFalse(f["plan"]["runtimeExecuted"])
                        r, = [r for r in f["tam"]["relations"] if r["id"] == rid]
                        self.assertEqual((r["source"], r["expected"]), ("npg-outsider", "deny"))
                        for stage in ("opened", "before", "after"):
                            nodes = {
                                d["metadata"]["name"]: d["spec"]["template"]["spec"]["nodeSelector"]["kubernetes.io/hostname"]
                                for d in f[stage]["items"] if d["kind"] == "Deployment"
                            }
                            self.assertEqual(nodes[r["source"]], "a")
                            self.assertEqual(nodes[r["destination"]], "b" if cross else "a")

    def test_control_and_missed_drift(self):
        from scripts.replay_vm_placement import stage_expectation
        target = dict(id="r015", expected="deny")
        result = dict(referenceDrift={}, selectedDrift={}, untested=[])
        for stage in ("baseline", "reference", "selected", "restore"):
            self.assertEqual(stage_expectation(stage, target, result), (0, "policy-denied"))
        result["untested"] = ["r005"]
        self.assertEqual(stage_expectation("selected", target, result), (3, "policy-denied"))
        result["untested"] = []
        result["referenceDrift"]["r015"] = "over-permission"
        self.assertEqual(stage_expectation("reference", target, result), (1, "connected"))
        self.assertEqual(stage_expectation("selected", target, result), (0, "policy-denied"))
        result["selectedDrift"]["r010"] = "under-permission"
        self.assertEqual(stage_expectation("selected", target, result), (1, "policy-denied"))
        result["selectedDrift"]["r015"] = "under-permission"
        with self.assertRaises(ValueError):
            stage_expectation("selected", target, result)
