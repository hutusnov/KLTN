import io
import json
from contextlib import redirect_stdout
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from netpolguard.cli import main
from netpolguard.runtime.confirmation import remaining
from scripts.synthetic_lab import generate
from scripts.run_overlap_retry import check_decision


def fixture():
    report = dict(summary=dict(match=4, fullyObservedRelations=4, totalRelations=9, untested=5),
                  orchestration=dict(exitCode=3), exitCode=3, runtimeExecuted=True)
    data = dict(originalInventory={"alpha": "v1"}, policySnapshotSha256="p", controlInventory={},
                controlConfig={}, status="complete", inventoryStable=True, cleanup=[dict(deleted=True)],
                safetyBudget=dict(maxProbePods=5, probePods=1, maxMeasurementAttempts=40,
                                  measurementAttempts=4, maxTotalAttempts=200, totalAttemptsUpperBound=24,
                                  accepted=True, scopeEnforced=True, includesControlTraffic=True))
    return report, data


class ConfirmationTests(unittest.TestCase):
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
        for changed, warning, expected in ((False, False, 0), (True, False, 3), (False, True, 0)):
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
                if changed:
                    second["originalInventory"]["alpha"] = "v2"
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
