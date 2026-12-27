from pathlib import Path
import unittest

import yaml

from scripts.audit_ci_history import EXPECTED, read


ROOT = Path(__file__).resolve().parents[1]


class CiEvidenceTests(unittest.TestCase):
    def test_only_regression_can_publish(self):
        workflow = yaml.safe_load((ROOT / ".github/workflows/aws-runtime-lab.yml").read_bytes())
        steps = workflow["jobs"]["runtime"]["steps"]
        prep = next(x for x in steps if x.get("id") == "prepare")
        self.assertEqual(prep["env"]["VALIDATION_SUITE"], "${{ inputs.suite }}")
        self.assertIn('--suite "$VALIDATION_SUITE"', prep["run"])
        publish = [s for s in steps if "pr_gate.py publish" in s.get("run", "")
                   or "pr-status.json" in s.get("with", {}).get("path", "")]
        self.assertEqual(len(publish), 2)
        for step in publish:
            self.assertEqual(step["if"], "always() && steps.prepare.outcome == 'success' && inputs.suite == 'regression'")

    def test_historical_scope(self):
        data = read(ROOT / "docs/experiments/ci-history.json")
        self.assertFalse(data["newWorkflowExecuted"])
        self.assertEqual(len(data["runs"]), 2)
        for r in data["runs"]:
            self.assertEqual(set(r["cases"]), set(EXPECTED))
            self.assertFalse(r["fourCaseReplay"])
            self.assertTrue(all(c["controllerReplay"] for c in r["cases"].values()))
            self.assertGreater(r["lastUpdateSeconds"], r["suiteSeconds"])
            for case, row in r["cases"].items():
                self.assertEqual(row["classifications"], EXPECTED[case])
                self.assertEqual(row["exitCode"], int(case != "baseline"))
                self.assertEqual(row["attempts"], 18)
                self.assertTrue(row["rawReplay"])
                self.assertEqual(row["sampleCount"], row["attempts"])
        self.assertEqual(len({row["observationId"] for run in data["runs"]
                              for row in run["cases"].values()}), 6)

    def test_timing_scope(self):
        data = read(ROOT / "docs/experiments/ci-history.json")
        for row, ready, deploy in zip(data["runs"], [55, 39], [14.185868, 16.750998], strict=True):
            p = row["phases"]
            self.assertIsNone(p["clusterCreationSeconds"])
            self.assertEqual(p["nodeRegistrationToReadySeconds"], ready)
            self.assertEqual(p["deploymentToReadySeconds"], deploy)
            self.assertEqual(set(p["probeCommandSeconds"]), set(EXPECTED))
            self.assertLess(deploy + sum(p["probeCommandSeconds"].values()), row["suiteSeconds"])

    def test_unready_node_is_not_a_completed_setup(self):
        from scripts.audit_ci_history import phase_times
        stamp = "2026-11-14T13:08:34Z"
        node = {"metadata": {"creationTimestamp": stamp}, "status": {"conditions": [
            {"type": "Ready", "status": "False", "lastTransitionTime": stamp}]}}
        with self.assertRaisesRegex(ValueError, "node timeline"):
            phase_times({"startedAt": stamp}, {"items": [node]})
