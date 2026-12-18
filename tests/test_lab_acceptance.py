"""Acceptance must reject wrong drift, missing evidence and failed restoration."""
from contextlib import redirect_stdout
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch

spec = importlib.util.spec_from_file_location('lab_runner', Path(__file__).resolve().parents[1] / 'scripts/run_s2_lab.py')
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)


from ci_case_fixture import report_for


class LabAcceptanceTests(unittest.TestCase):
    def test_summary_cannot_hide_incomplete_measurement(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.json"
            for flaw in ("partial", "missing", "replica", "control", "inconsistent", "reused"):
                with self.subTest(flaw=flaw):
                    doc = report_for("blocked")
                    a, b = doc["relations"][0]["probes"]
                    if flaw == "partial":
                        doc["strategy"] = "change-aware"
                    elif flaw == "missing":
                        a["attempts"].pop()
                    elif flaw == "replica":
                        b["destination"] = a["destination"]
                    elif flaw == "control":
                        a["attempts"][0]["checks"]["controlsHealthy"] = False
                    elif flaw == "inconsistent":
                        a["attempts"][1]["outcome"] = "connected"
                    else:
                        b["probeId"] = a["probeId"]
                    path.write_text(json.dumps(doc))
                    self.assertFalse(lab.assess_case("blocked", 1, path)["passed"])

    def test_same_exit_code_with_wrong_relation_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'report.json'
            doc = report_for('blocked')
            path.write_text(json.dumps(doc))
            self.assertTrue(lab.assess_case('blocked', 1, path)['passed'])
            doc['relations'][0]['classification'], doc['relations'][1]['classification'] = (
                doc['relations'][1]['classification'], doc['relations'][0]['classification'])
            path.write_text(json.dumps(doc))
            self.assertFalse(lab.assess_case('blocked', 1, path)['passed'])

    def test_missing_duplicate_and_inconclusive_reports_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'report.json'
            self.assertFalse(lab.assess_case('baseline', 0, path)['passed'])
            for change in ('duplicate', 'inconclusive', 'summary', 'cleanup', 'replay'):
                doc = report_for('baseline')
                if change == 'duplicate':
                    doc['relations'].append(doc['relations'][0])
                elif change == 'inconclusive':
                    doc['summary']['inconclusive'] = 1
                elif change == 'summary':
                    doc['summary']['match'] = 2
                elif change == 'cleanup':
                    doc['runtimeStatus'] = 'cleanup-failed'
                else:
                    doc['runtimeExecuted'] = False
                path.write_text(json.dumps(doc))
                self.assertFalse(lab.assess_case('baseline', 0, path)['passed'])

    def run_lab(self, output, mode, extra=()):
        def execute(command, **kwargs):
            if 'netpolguard.runtime.preflight' in command and mode == 'preflight':
                return Mock(returncode=3, stdout='', stderr='not ready')
            if 'probe' in command:
                path = Path(command[command.index('--output') + 1])
                if mode == 'timeout':
                    raise subprocess.TimeoutExpired(command, 600, output=b'partial evidence', stderr=b'timed out')
                path.mkdir()
                case = path.name
                if case == 'baseline' and mode == 'bad-pr':
                    case = 'blocked'
                if case == 'restored':
                    case = 'open' if mode == 'drift' else 'baseline'
                doc = report_for(case)
                doc['runId'] = case if mode == 'reuse' else path.name
                (path / 'report.json').write_text(json.dumps(doc))
                return Mock(returncode=doc['exitCode'], stdout='', stderr='')
            if mode == 'restore' and command[-1] == 'examples/runtime/baseline.yaml':
                # The first application succeeds; final restore fails.
                self.baseline_calls += 1
                if self.baseline_calls == 2:
                    return Mock(returncode=1, stdout='', stderr='restore failed')
            return Mock(returncode=0, stdout='', stderr='')
        self.baseline_calls = 0
        with patch.object(lab.subprocess, 'run', side_effect=execute) as run, redirect_stdout(io.StringIO()):
            code = lab.main(['--context', 'lab', '--kubeconfig', 'explicit.config', '--output', str(output), *extra])
        return code, run

    def test_preflight_failure_never_changes_cluster(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / 'new'
            code, run = self.run_lab(output, 'preflight')
            self.assertEqual(code, 1)
            self.assertEqual(run.call_count, 1)
            self.assertFalse(json.loads((output / 'verification.json').read_text())['passed'])

    def test_probe_timeout_preserves_log_and_restores(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / 'new'
            code, _ = self.run_lab(output, 'timeout')
            self.assertEqual(code, 1)
            report = json.loads((output / 'verification.json').read_text())
            self.assertTrue(report['baselineRestoreSucceeded'])
            self.assertIn('partial evidence', (output / 'probe-baseline.txt').read_text())
            self.assertTrue(any(s['exitCode'] == 124 for s in report['steps']))

    def test_failed_restoration_cannot_pass(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / 'new'
            code, _ = self.run_lab(output, 'restore')
            report = json.loads((output / 'verification.json').read_text())
            self.assertTrue(all(c['passed'] for c in report['checks']))
            self.assertEqual(code, 1)
            self.assertFalse(report['baselineRestoreSucceeded'])

    def test_success_and_refusal_to_overwrite(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / 'new'
            code, _ = self.run_lab(output, 'success')
            self.assertEqual(code, 0)
            saved = (output / 'verification.json').read_bytes()
            code, run = self.run_lab(output, 'success')
            self.assertEqual(code, 2)
            run.assert_not_called()
            self.assertEqual(saved, (output / 'verification.json').read_bytes())

    def test_restore_requires_new_complete_baseline(self):
        for mode in ('success', 'drift', 'reuse'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as temp:
                output = Path(temp) / 'new'
                code, _ = self.run_lab(output, mode)
                report = json.loads((output / 'verification.json').read_text())
                self.assertTrue(report['restoredBaselineProbed'])
                self.assertEqual(report['restoreCheck']['passed'], mode == 'success')
                self.assertEqual(code, int(mode != 'success'))

    def test_bad_pr_recovers_with_controller_policy_but_still_fails(self):
        import hashlib
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            trusted = root / 'approved.yaml'
            trusted.write_bytes((lab.ROOT / 'examples/runtime/baseline.yaml').read_bytes())
            sha = hashlib.sha256(trusted.read_bytes()).hexdigest()
            out = root / 'output'
            code, run = self.run_lab(out, 'bad-pr', ['--restore-policy', str(trusted), '--restore-sha256', sha])
            report = json.loads((out / 'verification.json').read_bytes())
            self.assertEqual(code, 1)
            self.assertEqual(report['failure'], 'Unexpected result for baseline')
            self.assertTrue(report['restoreCheck']['passed'])
            self.assertFalse(report['passed'])
            self.assertEqual(report['restorePolicySha256'], sha)
            applied = [c.args[0][-1] for c in run.call_args_list if 'apply' in c.args[0]]
            self.assertEqual(applied[-2], 'examples/runtime/baseline.yaml')
            self.assertEqual(applied[-1], str(out / 'controller-baseline.yaml'))
            self.assertEqual(Path(applied[-1]).read_bytes(), trusted.read_bytes())
