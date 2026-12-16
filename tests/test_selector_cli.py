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
            with patch("netpolguard.runtime.runner.RuntimeClient", return_value=Mock(controls=[])), \
                 patch("netpolguard.runtime.runner.dedicated_probe", side_effect=ValidationError("stop")) as backend, \
                 redirect_stdout(io.StringIO()):
                code = main(["probe", *args, "--controls", str(controls), "--context", "test-only",
                             "--output", str(output)])
            self.assertEqual(code, 3)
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
