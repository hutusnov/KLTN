from copy import deepcopy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock

from scripts.prepare_s2 import FULL, S2, RULE, prepare, export, read, digest
from scripts.run_s2_block import Block


class BlockTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.small = prepare("small")
        cls.medium = prepare("medium")

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dest = Path(temp.name) / "new"
        self.block = Block(self.small, self.dest, "kind-test", Path(__file__))

    def test_schedules_and_replica_costs(self):
        for plan, full, selected, sha in [
            (self.small, 7470, 360, "57016e20fff747b86103e638df94d7cbe34ceafbe7c594f580e973a00fefcb79"),
            (self.medium, 42570, 2160, "b306d87e9d2a0980a8156223aefad4efcb4c8f3a3f0faf1cc28ef3c523722f76")]:
            self.assertEqual(digest(plan["before"]), sha)
            self.assertFalse(plan["runtimeExecuted"])
            for strategy, expected in [(FULL, full), (S2, selected)]:
                self.assertEqual(sum(plan["cases"][r["key"]]["plannedAttempts"][strategy]
                                     for r in plan["schedule"]), expected)
            self.assertTrue(all(not c["fallback"] for c in plan["cases"].values()))

    def test_scale_changes_only_replicas_and_costs(self):
        small, medium = self.small, self.medium
        for field in ("selectionRule", "config", "schedule"):
            self.assertEqual(small[field], medium[field], field)
        self.assertEqual(len(small["schedule"]), 90)
        self.assertEqual(small["inputs"].keys(), medium["inputs"].keys())
        changes = {}
        for app, data in small["inputs"].items():
            scaled = deepcopy(medium["inputs"][app])
            for old, new in zip(data["app"]["items"], scaled["app"]["items"], strict=True):
                if old == new:
                    continue
                self.assertEqual(old["kind"], "Deployment")
                key = (old["metadata"]["namespace"], old["metadata"]["name"])
                self.assertNotIn(key, changes)
                changes[key] = old["spec"]["replicas"], new["spec"]["replicas"]
                self.assertEqual(changes[key], (2, 6) if app == "teastore" else (1, 3))
                new["spec"]["replicas"] = changes[key][0]
            self.assertEqual(data, scaled)
        self.assertEqual(len(changes), 14)

        def normalized(resources):
            result = deepcopy(resources)
            for obj in result:
                if obj["kind"] != "Deployment":
                    continue
                key = (obj["metadata"]["namespace"], obj["metadata"]["name"])
                if key in changes:
                    self.assertEqual(obj["spec"]["replicas"], changes[key][1])
                    obj["spec"]["replicas"] = changes[key][0]
            return result

        self.assertEqual(small["before"], normalized(medium["before"]))
        self.assertEqual(small["cases"].keys(), medium["cases"].keys())
        for key, case in small["cases"].items():
            scaled = medium["cases"][key]
            for field in ("app", "resource", "selected", "fallback"):
                self.assertEqual(case[field], scaled[field], key)
            self.assertEqual(case["after"], normalized(scaled["after"]), key)
            tea = case["app"] == "teastore"
            self.assertEqual(case["plannedAttempts"], {FULL: 83, S2: 6 if tea else 2})
            self.assertEqual(scaled["plannedAttempts"], {FULL: 473, S2: 42 if tea else 6})

    def test_offline_export_never_overwrites(self):
        with patch("subprocess.run", side_effect=AssertionError):
            export(self.small, self.dest)
            with self.assertRaises(FileExistsError):
                export(self.small, self.dest)
        self.assertEqual(read(self.dest / "schedule.json")["selectionRule"], RULE)

    def test_failure_restores_deleted_or_replaced_policy(self):
        self.dest.mkdir()
        for mutation in ("missing-app-policy", "missing-rule"):
            row = next(r for r in self.small["schedule"] if r["key"] == "teastore/" + mutation)
            with patch.object(self.block, "kube") as kube, patch.object(self.block, "baseline") as base, \
                 patch.object(self.block, "run_strategy", side_effect=RuntimeError("interrupted")):
                with self.assertRaisesRegex(RuntimeError, "interrupted"):
                    self.block.trial(row)
                folder = self.dest / ("case%02d" % row["index"])
                self.assertEqual(kube.call_count, 2)
                self.assertEqual(kube.call_args_list[0].args[0],
                                 "delete" if mutation == "missing-app-policy" else "apply")
                self.assertEqual(kube.call_args.args[0], "apply")
                self.assertIn(kube.call_args.kwargs["body"], self.small["before"])
                base.assert_called_once_with(folder / "restored")
                self.assertFalse((folder / "verified.json").exists())

    def test_bad_namespace_never_reaches_mutation(self):
        self.dest.mkdir()
        self.block.kube = Mock(side_effect=[{"items": [{}]}, {}, {"spec": {"template": {
            "spec": {"containers": [{"image": "test"}]}}}}, {"metadata": {}}])
        with self.assertRaisesRegex(ValueError, "Unmanaged"):
            self.block.preflight()
        self.assertTrue(all(c.args[0] in ("get", "version") for c in self.block.kube.call_args_list))

    def test_partial_exit_not_accepted_for_full(self):
        for strategy in (S2, FULL):
            folder = self.dest / strategy
            folder.mkdir(parents=True)
            with patch("subprocess.call", return_value=3) as call:
                if strategy == FULL:
                    with self.assertRaises(ValueError):
                        self.block.probe(folder, strategy, "teastore")
                else:
                    self.block.probe(folder, strategy, "teastore")
                cmd = call.call_args.args[0]
                self.assertEqual(RULE in cmd, strategy == S2)
                self.assertIn("1000m", cmd)
                self.assertIn("kltn-s4-teastore", cmd)

    def test_never_apply_to_implicit_context_or_invalid_range(self):
        with self.assertRaises(ValueError):
            Block(self.small, self.dest, "default", Path(__file__))
        with self.assertRaises(ValueError):
            self.block.execute(1, 17, 2)
        self.assertFalse(self.dest.exists())

    def test_probe_window_is_not_zero_for_skipped_app(self):
        from scripts.audit_s2_pair import probe_window
        self.assertIsNone(probe_window({"status": "not-run", "samples": []}, 2))
        for invalid in (None, 0, -1, True, float("nan"), 2.1):
            with self.assertRaisesRegex(ValueError, "Invalid probe window"):
                probe_window({"samples": [{}], "stageSeconds": {"probeWindow": invalid}}, 2)

    def test_runner_order_and_elapsed_audit(self):
        import json
        from scripts.audit_s2_pair import branch_times
        self.dest.mkdir()
        (self.dest / "order.json").write_text(json.dumps({"order": [S2, FULL]}))
        with (patch.object(self.block, "probe"),
              patch("scripts.run_s2_block.time.monotonic", side_effect=[10, 12, 13, 16])):
            for strategy in (S2, FULL):
                self.block.run_strategy(self.dest / strategy, strategy)
        self.assertEqual(list(branch_times(self.dest)), [S2, FULL])
        path = self.dest / FULL / "elapsed.json"
        data = read(path)
        data["wallSeconds"] += 1
        path.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "Inconsistent branch clock"):
            branch_times(self.dest)
