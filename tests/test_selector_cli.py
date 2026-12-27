import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

from netpolguard.cli import main
from netpolguard.documents import DocumentInputError
from netpolguard.probe_planner import build_plan
from netpolguard.probe_planner.relation_pilot import plan_relations
from netpolguard.runtime.core import ValidationError
from scripts.rq2_synthetic import scenarios


S2 = "relation-endpoints-v1"


class SelectorTests(unittest.TestCase):
    def test_planner_matches_offline_selection(self):
        for split in (True, False):
            for case, tam, old, new in scenarios(split, "renamed-"):
                with self.subTest(split=split, case=case):
                    expected = plan_relations(tam, old, new, tam)
                    plan = build_plan(tam, "change-aware", old, new, tam, selection_rule=S2)
                    self.assertEqual(plan["selectionRule"], S2)
                    self.assertEqual(plan["fallbackReason"], expected["fallbackReason"])
                    self.assertEqual(plan["omittedRelationIds"], expected["untested"])
                    self.assertEqual([r["relationId"] for r in plan["selectedRelations"]], expected["selected"])

    def test_namespace_and_baseline_guards(self):
        _, tam, old, new = next(scenarios(False))
        for item in old + new:
            item["metadata"].pop("namespace", None)
        for rule in (S2, "unknown"):
            with self.assertRaises(DocumentInputError):
                build_plan(tam, selection_rule=rule)
        args = (tam, "change-aware", old, new)
        self.assertEqual(build_plan(*args, selection_rule=S2)["fallbackReason"], "baseline-tam-missing")
        plan = build_plan(*args, tam, "front", selection_rule=S2)
        self.assertIsNone(plan["fallbackReason"])
        self.assertEqual(len(plan["selectedRelations"]), 4)
        self.assertEqual(build_plan(*args, tam, "front")["selectionRule"], "namespace-endpoints-v1")

    def test_uncomparable_scope_still_writes_evidence(self):
        _, tam, old, new = next(scenarios(False))
        policy, = [x for x in new if x["kind"] == "NetworkPolicy"]
        policy["spec"]["ingress"] = None
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            output = root / "run"
            controls = Path(__file__).resolve().parents[1] / "examples/runtime/controls.json"
            args = ["probe", "--strategy", "change-aware", "--selection-rule", S2,
                    "--controls", str(controls), "--context", "test-only", "--output", str(output)]
            for key, data in (("tam", tam), ("baseline-tam", tam), ("before", old), ("after", new)):
                path = root / (key + ".json")
                path.write_text(json.dumps(data))
                args.extend(["--" + key, str(path)])

            def stop(*args, **kwargs):
                kwargs["evidence"]["policySnapshot"] = {"policies": []}
                raise ValidationError("stop")

            with patch("netpolguard.runtime.runner.RuntimeClient", return_value=Mock(controls=[])), \
                 patch("netpolguard.runtime.runner.dedicated_probe", side_effect=stop), redirect_stdout(io.StringIO()):
                self.assertEqual(main(args), 3)
            report = json.loads((output / "report.json").read_text())
            self.assertEqual(report["policyScopeWarning"]["uncompared"], ["front/two"])
            self.assertIn("Unable to compare", (output / "report.md").read_text())
            self.assertEqual(json.loads((output / "evidence.json").read_text())["policyScope"]["uncompared"],
                             ["front/two"])
            for name in ("oam", "report", "tam", "logical-plan"):
                self.assertTrue(json.loads((output / (name + ".json")).read_text()))

    def test_cli_sends_only_affected_flows(self):
        _, tam, old, new = next(scenarios(False))
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            args = ["--strategy", "change-aware", "--selection-rule", S2]
            for key, data in (("tam", tam), ("baseline-tam", tam), ("before", old), ("after", new)):
                path = root / (key + ".json")
                path.write_text(json.dumps(data))
                args.extend(["--" + key, str(path)])
            buf = io.StringIO()
            with redirect_stdout(buf):
                self.assertEqual(main(["plan-probes", *args]), 0)
            plan = json.loads(buf.getvalue())
            output = root / "run"
            controls = Path(__file__).resolve().parents[1] / "examples/runtime/controls.json"
            def stop(*args, **kwargs):
                kwargs["evidence"]["policySnapshot"] = {"policies": []}
                raise ValidationError("stop")

            with patch("netpolguard.runtime.runner.RuntimeClient", return_value=Mock(controls=[])), \
                 patch("netpolguard.runtime.runner.dedicated_probe", side_effect=stop) as backend, \
                 redirect_stdout(io.StringIO()):
                code = main(["probe", *args, "--controls", str(controls), "--context", "test-only",
                             "--output", str(output)])
            self.assertEqual(code, 3)
            self.assertIn("Scope warning", (output / "report.md").read_text())
            self.assertTrue(json.loads((output / "evidence.json").read_text())["policyScope"]["onlyInManifest"])
            self.assertEqual(json.loads((output / "logical-plan.json").read_text()), plan)
            with redirect_stdout(io.StringIO()):
                replay = root / "replay"
                self.assertEqual(main(["run-offline", *args, "--oam", str(output / "oam.json"),
                                       "--output-dir", str(replay)]), 3)
            directory, = replay.iterdir()
            self.assertEqual(json.loads((directory / "logical-plan.json").read_text()), plan)
            manifest = json.loads((directory / "run.json").read_text())
            self.assertEqual(manifest["selectionRule"], S2)
            self.assertFalse(manifest["runtimeExecuted"])
            backend.assert_called_once()
            flows = backend.call_args.kwargs["selected"]
            self.assertEqual(len(flows), 4)
            self.assertEqual({flow.destination for flow in flows}, {"alpha"})

    def test_live_selector_expansion_stops_before_probes(self):
        from copy import deepcopy
        _, tam, old, new = next(scenarios(True))
        extra = deepcopy(old[-1])
        extra["metadata"]["name"] = "live-only"
        extra["spec"]["podSelector"] = {"matchLabels": {"extra": "yes"}}
        extra["spec"]["ingress"] = [{}]
        new.append(extra)
        inventory = {w["id"]: [dict(namespace=w["namespace"], labels=dict(w["matchLabels"]))]
                     for w in tam["workloads"]}
        initial = plan_relations(tam, old, new, tam, inventory=inventory)
        self.assertEqual(len(initial["selected"]), 4)
        inventory["beta"].append(deepcopy(inventory["beta"][0]))
        inventory["beta"][1]["labels"]["extra"] = "yes"
        expected = sorted(r["id"] for r in tam["relations"] if r["destination"] == "beta")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            output = root / "out"
            args = ["probe", "--strategy", "change-aware", "--selection-rule", S2,
                    "--context", "test-only", "--output", str(output)]
            for key, data in (("tam", tam), ("baseline-tam", tam), ("before", old),
                              ("after", new), ("controls", {})):
                path = root / (key + ".json")
                path.write_text(json.dumps(data))
                args.extend(["--" + key, str(path)])
            client = Mock(controls=[])
            with (patch("netpolguard.runtime.runner.RuntimeClient", return_value=client),
                  patch("netpolguard.runtime.dedicated.validate_scope"),
                  patch("netpolguard.runtime.dedicated.workload_inventory", return_value=inventory),
                  redirect_stdout(io.StringIO())):
                self.assertEqual(main(args), 3)
            evidence = json.loads((output / "evidence.json").read_text())
            self.assertEqual(evidence["liveScope"]["missing"], expected)
            self.assertEqual(evidence["status"], "failed")
            client.run.assert_not_called()

    def test_empty_scope_read_only(self):
        from copy import deepcopy
        from scripts.audit_s2_pair import replay_guard
        _, tam, old, _ = next(scenarios(True))
        extra = deepcopy(old[-1])
        extra["metadata"]["name"] = "live-only"
        extra["spec"]["podSelector"] = {"matchLabels": {"extra": "yes"}}
        extra["spec"]["ingress"] = [{}]
        new = old + [extra]
        for enabled, injected in ((False, True), (True, False), (True, True)):
            with self.subTest(enabled=enabled, injected=injected), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                output = root / "out"
                args = ["probe", "--strategy", "change-aware", "--selection-rule", S2,
                        "--context", "test-only", "--output", str(output)]
                if enabled:
                    args.append("--check-empty-scope")
                for key, data in (("tam", tam), ("baseline-tam", tam), ("before", old),
                                  ("after", new), ("controls", {})):
                    path = root / (key + ".json")
                    path.write_text(json.dumps(data))
                    args.extend(["--" + key, str(path)])
                client = Mock(controls=[], control_config=None)
                inventory = {w["id"]: [dict(namespace=w["namespace"], labels=dict(w["matchLabels"]))]
                             for w in tam["workloads"]}
                if injected:
                    inventory["beta"][0]["labels"]["extra"] = "yes"
                client.pods.side_effect = lambda w: inventory[w["id"]]
                with (patch("netpolguard.runtime.runner.RuntimeClient", return_value=client),
                      patch("netpolguard.runtime.runner.dedicated_probe") as backend, redirect_stdout(io.StringIO())):
                    self.assertEqual(main(args), 3)
                backend.assert_not_called()
                self.assertEqual(client.pods.call_count, len(inventory) if enabled else 0)
                evidence = json.loads((output / "evidence.json").read_text())
                text = (output / "report.md").read_text()
                self.assertNotIn("offline validation", text)
                self.assertIn("Runtime samples recorded: no", text)
                self.assertIn("exit code: 3", text)
                if enabled and injected:
                    self.assertIn("Rerun the full matrix", text)
                    self.assertIn("client-beta-81", text)
                else:
                    self.assertIn("Connectivity was not measured", text)
                mode, missing = replay_guard(tam, old, new, set(), evidence)
                self.assertEqual(mode, "emptyScopeChecked" if enabled else "noS2Inventory")
                self.assertEqual(evidence["status"], "failed" if enabled and injected else "not-run")
                self.assertEqual(len(missing), 4 if enabled and injected else 0)
                if enabled:
                    evidence["liveScope"]["missing"] = ["fake"]
                    with self.assertRaisesRegex(ValueError, "disagrees"):
                        replay_guard(tam, old, new, set(), evidence)

    def test_empty_scope_checks_namespace_before_reading(self):
        from netpolguard.runtime.runner import run
        _, tam, _, _ = next(scenarios(True))
        client = Mock(controls=[], control_config=None)
        guard = Mock()
        _, report, evidence = run(tam, client, "test-only", strategy="change-aware",
                                  relation_ids=[], allowed_namespaces=["outside"], scope_check=guard)
        client.pods.assert_not_called()
        guard.assert_not_called()
        self.assertEqual(evidence["status"], "failed")
        self.assertIn("namespace", evidence["error"])
        self.assertEqual(report["orchestration"]["exitCode"], 3)
