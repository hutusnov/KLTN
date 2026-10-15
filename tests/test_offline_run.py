from contextlib import redirect_stdout
from copy import deepcopy
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from netpolguard.cli import main
from netpolguard.documents import DocumentInputError, load_document
from netpolguard.orchestration import run_offline

ROOT = Path(__file__).resolve().parents[1]


class OfflineRunTests(unittest.TestCase):
    def setUp(self):
        self.tam = load_document(ROOT / "examples/tam/minimal.yaml")
        self.oam = load_document(ROOT / "examples/oam/match.json")
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

    def run_case(self, **kwargs):
        return run_offline(self.tam, self.oam, self.temp.name, **kwargs)

    def report(self, result):
        return json.loads((Path(result["outputDirectory"]) / "report.json").read_text())

    def test_pass_artifacts_hashes_and_no_input_mutation(self):
        saved = deepcopy([self.tam, self.oam])
        result = self.run_case()
        self.assertEqual(result["exitCode"], 0)
        path = Path(result["outputDirectory"])
        manifest = json.loads((path / "run.json").read_text())
        for name, digest in manifest["artifactSha256"].items():
            self.assertEqual(hashlib.sha256((path / name).read_bytes()).hexdigest(), digest)
        self.assertFalse(manifest["runtimeExecuted"])
        self.assertIn("offline replay", (path / "report.md").read_text())
        self.assertEqual([self.tam, self.oam], saved)

    def test_drift_exit_one(self):
        for attempt in self.oam["attempts"]:
            if attempt["probeId"] == "probe-1":
                attempt["outcome"] = "timeout"
        self.assertEqual(self.run_case()["exitCode"], 1)

    def test_missing_relation_remains_inconclusive(self):
        self.oam["plan"] = self.oam["plan"][:1]
        self.oam["attempts"] = [a for a in self.oam["attempts"] if a["probeId"] == "probe-1"]
        result = self.run_case()
        self.assertEqual(result["exitCode"], 3)
        self.assertEqual(self.report(result)["summary"]["untested"], 1)

    def test_oam_strategy_mismatch_rejected(self):
        self.oam["strategy"] = "change-aware"
        result = self.run_case()
        self.assertEqual(result["exitCode"], 2)
        self.assertIn("plan.strategy_mismatch", {i["code"] for i in self.report(result)["issues"]})

    def test_no_changes_rejects_observations_outside_plan(self):
        self.oam["strategy"] = "change-aware"
        result = self.run_case(strategy="change-aware", before=[], after=[], baseline_tam=self.tam)
        self.assertEqual(result["exitCode"], 2)
        self.assertIn("plan.unselected_relation", {i["code"] for i in self.report(result)["issues"]})

    def test_empty_plan_and_oam_never_pass(self):
        self.oam.update(strategy="change-aware", plan=[], attempts=[])
        result = self.run_case(strategy="change-aware", before=[], after=[], baseline_tam=self.tam)
        self.assertEqual(result["exitCode"], 3)

    def test_invalid_oam_is_saved_and_rejected(self):
        self.oam["metadata"]["tamSha256"] = "0" * 64
        result = self.run_case()
        self.assertEqual(result["exitCode"], 2)
        self.assertTrue((Path(result["outputDirectory"]) / "oam.json").exists())

    def test_repeated_runs_never_overwrite(self):
        first = self.run_case()
        original = (Path(first["outputDirectory"]) / "run.json").read_bytes()
        second = self.run_case()
        self.assertNotEqual(first["outputDirectory"], second["outputDirectory"])
        self.assertEqual(original, (Path(first["outputDirectory"]) / "run.json").read_bytes())

    def test_invalid_tam_and_output_path(self):
        with self.assertRaises(DocumentInputError):
            run_offline({}, self.oam, self.temp.name)
        path = Path(self.temp.name) / "occupied"
        path.write_text("keep")
        with self.assertRaises(DocumentInputError):
            run_offline(self.tam, self.oam, path)
        self.assertEqual(path.read_text(), "keep")

    def test_cli_replay_and_missing_input(self):
        args = ["run-offline", "--tam", str(ROOT / "examples/tam/minimal.yaml"),
                "--oam", str(ROOT / "examples/oam/match.json"), "--output-dir", self.temp.name]
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(main(args), 0)
        self.assertFalse(json.loads(output.getvalue())["runtimeExecuted"])
        args[2] = str(Path(self.temp.name) / "missing.yaml")
        with redirect_stdout(io.StringIO()):
            self.assertEqual(main(args), 2)


if __name__ == "__main__":
    unittest.main()
