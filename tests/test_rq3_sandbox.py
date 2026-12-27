import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.rq3_sandbox import DOCS, read, relocate
from scripts.bind_rq3_sandbox import bind


class SandboxTests(unittest.TestCase):
    def test_preserve_cases(self):
        data = read(DOCS / "rq3-sandbox.json")
        self.assertFalse(data["runtimeExecuted"])
        rows = data["cases"]
        original = read(DOCS / "rq3-rule-replay.json")["cases"]
        self.assertEqual(len({r["namespace"] for r in rows}), 10)
        self.assertEqual({r["case"] for r in rows}, {r["case"] for r in original if r["status"] == "proposed"})
        for row in rows:
            old, = [x for x in original if x["case"] == row["case"]]
            self.assertEqual(row["sourceOam"], old["oamSha256"])
            self.assertEqual(row["observed"], old["observed"])
            self.assertTrue(row["namespace"].startswith("npg-remediation-"))
            self.assertNotEqual(row["candidate"], old["afterSha256"])

    def test_no_unchecked_cross_namespace_rewrite(self):
        for extra in ({"namespaceSelector": {}}, {"address": "svc.old.svc"}):
            with self.assertRaises(ValueError):
                relocate({"metadata": {"namespace": "old"}, "spec": extra}, "old", "new")

    @patch("scripts.bind_rq3_sandbox.save")
    @patch("scripts.bind_rq3_sandbox.propose")
    @patch("scripts.bind_rq3_sandbox.replay")
    @patch("scripts.bind_rq3_sandbox.read")
    def test_distinct_measurements_required(self, loader, replay, propose, save):
        from netpolguard.remediation.core import digest
        policy = {"metadata": {"namespace": "npg-remediation-case00", "name": "p"}}
        row = dict(folder="case00", namespace="npg-remediation-case00", tam=digest({}),
                   fault=digest(policy), case="app/test", observed={"app/r1": "under-permission"})
        loader.side_effect = [{"cases": [row]}, {}, policy]
        replay.side_effect = [dict(runId="same", exitCode=0, drift={}),
                              dict(runId="same", exitCode=1, drift={"r1": "under-permission"})]
        with self.assertRaisesRegex(ValueError, "not reproduced"):
            bind(Path("case00"), None, None, None)
        propose.assert_not_called()
        save.assert_not_called()

class SandboxBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from scripts.rq3_sandbox import prepare
        cls.plan = prepare("small")

    def inputs(self, row):
        from copy import deepcopy
        from scripts.rq3_sandbox import resource_key
        app = row["case"].split("/")[0]
        case = self.plan["cases"][row["case"]]
        controls = deepcopy(self.plan["inputs"][app]["controls"])
        old = controls["sentinel"]["namespace"]
        ns = row["namespace"]
        controls["sentinel"]["namespace"] = ns
        base = [relocate(x, old, ns) for x in self.plan["before"] if x["metadata"]["namespace"] == old]
        policy, = [relocate(x, old, ns) for x in case["after"] if resource_key(x) == case["resource"]]
        def evidence(snapshot):
            policies = [relocate(x, old, ns) for x in snapshot
                        if x["kind"] == "NetworkPolicy" and x["metadata"]["namespace"] == old]
            return dict(controlConfig=deepcopy(controls), originalInventory={"app": ["one"]},
                        controlInventory=["control"], effectiveConfig={"attempts": 3},
                        policySnapshot=dict(policies=policies, namespaceLabels={
                            ns: {"netpolguard.io/purpose": "remediation-sandbox"}}))
        return base, controls, policy, evidence(self.plan["before"]), evidence(case["after"])

    def test_all_planned_transitions(self):
        from scripts.bind_rq3_sandbox import check_snapshots
        for row in read(DOCS / "rq3-sandbox.json")["cases"]:
            with self.subTest(case=row["case"]):
                check_snapshots(row, *self.inputs(row))

    def test_reject_wrong_binding(self):
        from scripts.bind_rq3_sandbox import check_snapshots
        row = read(DOCS / "rq3-sandbox.json")["cases"][0]
        base, controls, policy, good, bad = self.inputs(row)
        for changed in (good, dict(bad, controlConfig={}), dict(bad, controlInventory=["different"]),
                        dict(bad, effectiveConfig={"attempts": 1}), dict(bad, originalInventory={"app": ["two"]}),
                        dict(bad, policySnapshot=dict(bad["policySnapshot"], namespaceLabels={row["namespace"]: {}})),
                        dict(bad, policySnapshot=dict(bad["policySnapshot"], policies=bad["policySnapshot"]["policies"][:-1]))):
            with self.assertRaises(ValueError):
                check_snapshots(row, base, controls, policy, good, changed)
        with self.assertRaises(ValueError):
            check_snapshots(row, base[:-1], controls, policy, good, bad)


class TrialInputs(unittest.TestCase):
    def test_bound_inputs_without_candidate(self):
        from tempfile import TemporaryDirectory
        from scripts.rq3_sandbox import prepare, prepare_trial
        plan = prepare("small")
        with TemporaryDirectory() as directory:
            root = Path(directory)
            for row in read(DOCS / "rq3-sandbox.json")["cases"]:
                folder = root / row["folder"]
                with self.assertRaisesRegex(ValueError, "digest mismatch"):
                    prepare_trial(plan, dict(row, fault="changed"), root)
                self.assertFalse(folder.exists())
                prepare_trial(plan, row, root)
                self.assertEqual({p.stem for p in folder.iterdir()},
                                 {"tam", "controls", "namespace", "base", "restore", "fault"})
                self.assertIn(read(folder / "restore.json"), read(folder / "base.json")["items"])
                self.assertNotIn(read(folder / "fault.json"), read(folder / "base.json")["items"])
                with self.assertRaises(FileExistsError):
                    prepare_trial(plan, row, root)

    def test_incomplete_trial_cannot_be_scored(self):
        from tempfile import TemporaryDirectory
        from scripts.audit_rq3_trial import audit
        from scripts.rq3_sandbox import prepare, prepare_trial
        row = read(DOCS / "rq3-sandbox.json")["cases"][0]
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "input").mkdir()
            prepare_trial(prepare("small"), row, root / "input")
            with self.assertRaises(FileNotFoundError):
                audit(root, row["folder"])
