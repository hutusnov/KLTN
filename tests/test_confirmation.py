import io
import json
from contextlib import redirect_stdout
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from netpolguard.cli import main
from netpolguard.runtime.confirmation import remaining, same_context
from scripts.synthetic_lab import generate
from scripts.run_overlap_retry import check_decision


def fixture():
    report = dict(summary=dict(match=4, fullyObservedRelations=4, totalRelations=9, untested=5),
                  orchestration=dict(exitCode=3), exitCode=3, runtimeExecuted=True)
    data = dict(originalInventory={"alpha": [dict(uid="v1", node="a")]}, policySnapshotSha256="p",
                controlInventory=[dict(uid="control", node="a")],
                controlConfig={}, status="complete", inventoryStable=True, cleanup=[dict(deleted=True)],
                safetyBudget=dict(maxProbePods=5, probePods=1, maxMeasurementAttempts=40,
                                  measurementAttempts=4, maxTotalAttempts=200, totalAttemptsUpperBound=24,
                                  accepted=True, scopeEnforced=True, includesControlTraffic=True))
    data["barrierBefore"] = [dict(node="a", agentUID="agent", repositoryRevision=2, endpoints=[
        dict(podUID=uid, endpointId=i, identity=100+i, revision=2)
        for i, uid in enumerate(("v1", "control", "probe"), 1)])]
    data["barrierAfter"] = deepcopy(data["barrierBefore"])
    return report, data


class ConfirmationTests(unittest.TestCase):
    def test_persistent_endpoints(self):
        _, first = fixture()
        for field, value in (("endpointId", 99), ("identity", 98), ("revision", 1)):
            for i in (0, 1):
                second = deepcopy(first)
                for stage in ("barrierBefore", "barrierAfter"):
                    second[stage][0]["endpoints"][i][field] = value
                self.assertFalse(same_context(first, second))
        for mutation in ("restart", "missing", "duplicate", "new_probe"):
            second = deepcopy(first)
            for stage in ("barrierBefore", "barrierAfter"):
                node = second[stage][0]
                if mutation == "restart":
                    node["agentUID"] = "other"
                elif mutation == "missing":
                    node["endpoints"].pop(0)
                elif mutation == "duplicate":
                    node["endpoints"].append(node["endpoints"][0])
                else:
                    node["endpoints"][2].update(podUID="replacement", endpointId=40)
            self.assertEqual(same_context(first, second), mutation == "new_probe")
        self.assertFalse(same_context(first, dict(first, barrierAfter=[])))
        self.assertFalse(same_context(first, dict(first, inventoryStable=False)))
        first.pop("barrierBefore")
        self.assertFalse(same_context(first, first))

    def test_no_retry(self):
        report, data = fixture()
        self.assertEqual(remaining(report, data), (4, 36, 176))
        for changes in (dict(status="failed"), dict(cleanup=[]), dict(cleanup=[dict(deleted=False)]),
                        dict(inventoryStable=False)):
            self.assertIsNone(remaining(report, dict(data, **changes)))
        for changes in (dict(runtimeExecuted=False), dict(exitCode=1, orchestration=dict(exitCode=1))):
            self.assertIsNone(remaining(dict(report, **changes), data))
        data["safetyBudget"]["maxTotalAttempts"] = 24
        self.assertIsNone(remaining(report, data))

    def test_cli(self):
        for changed, warning, expected in (
                (False, False, 0), ("pod", False, 3), ("endpoint", False, 3), (False, True, 0)):
            with self.subTest(changed=changed), TemporaryDirectory() as folder:
                root = Path(folder)
                for k, value in dict(generate(False))["overlap"].items():
                    (root / (k + ".json")).write_text(json.dumps(value), encoding="utf8")
                args = ["probe", "--context", "test", "--strategy", "change-aware", "--selection-rule",
                        "relation-endpoints-v1", "--confirm-partial", "--output", str(root / "out")]
                for key in ("tam", "before", "after", "controls"):
                    args.extend(["--" + key, str(root / (key + ".json"))])
                args.extend(["--baseline-tam", str(root / "tam.json")])
                report, data = fixture()
                if warning:
                    data["policySnapshot"] = {"policies": []}
                second = deepcopy(data)
                if changed == "pod":
                    second["originalInventory"]["alpha"][0]["uid"] = "v2"
                elif changed == "endpoint":
                    for stage in ("barrierBefore", "barrierAfter"):
                        second[stage][0]["endpoints"][0]["identity"] += 1
                full = dict(report, exitCode=0, orchestration=dict(exitCode=0))
                with patch("netpolguard.runtime.runner.RuntimeClient"), patch(
                    "netpolguard.runtime.runner.run", side_effect=[({}, report, data), ({}, full, second)]
                ) as runner, patch("netpolguard.cli.render_markdown", return_value=""), redirect_stdout(io.StringIO()):
                    self.assertEqual(main(args), 2)
                    runner.assert_not_called()
                    self.assertEqual(main(args + ["--allowed-namespaces", "npg-single-front"]), expected)
                self.assertEqual(runner.call_count, 2)
                kwargs = runner.call_args.kwargs
                self.assertEqual(kwargs["strategy"], "full-matrix")
                self.assertEqual(len(kwargs["relation_ids"]), 9)
                self.assertEqual(kwargs["max_total_attempts"], 176)
                self.assertEqual(kwargs["max_measurement_attempts"], 36)
                self.assertEqual(kwargs["max_probe_pods"], 4)
                decision = json.loads((root / "out/decision.json").read_text())
                self.assertEqual(decision["exitCode"], expected)
                self.assertEqual(decision["confirmed"], not changed)
                selected = json.loads((root / "out/selected/report.json").read_text())
                if warning:
                    expected_verdict = dict(selectedExitCode=3, confirmed=True, sameContext=True,
                                            finalReport="full/report.json", exitCode=0)
                    check_decision(root / "out", **expected_verdict)
                    (root / "out/decision.json").write_text(json.dumps(expected_verdict))
                    with self.assertRaisesRegex(ValueError, "Unexpected confirmation"):
                        check_decision(root / "out", **expected_verdict)
                    self.assertTrue(decision["selectedPolicyScopeWarning"]["onlyInManifest"])
                    self.assertEqual(decision["selectedPolicyScopeWarning"], selected["policyScopeWarning"])
                else:
                    self.assertNotIn("selectedPolicyScopeWarning", decision)
                self.assertNotIn("policyScopeWarning", json.loads((root / "out/full/report.json").read_text()))
                for name in ("selected", "full"):
                    self.assertTrue((root / "out" / name / "report.json").is_file())
