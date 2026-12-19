import json
from pathlib import Path
import tempfile
import unittest

from scripts.render_ci_summary import build, markdown, elapsed
from scripts.run_s2_lab import EXPECTED
from ci_case_fixture import report_for


class CiSummaryTests(unittest.TestCase):
    def fixture(self, root):
        runtime = root / 'evidence/runtime'
        runtime.mkdir(parents=True)
        steps = []
        for name, labels in EXPECTED.items():
            path = runtime / name
            path.mkdir()
            code = 0 if name == 'baseline' else 1
            report = report_for(name)
            (path / 'report.json').write_text(json.dumps(report))
            steps.append({'step': 'probe-' + name, 'exitCode': code})
        (runtime / 'verification.json').write_text(json.dumps({
            'passed': True, 'exitCode': 0, 'baselineRestoreSucceeded': True, 'steps': steps}))
        return runtime

    def test_expected_mutations_do_not_mean_every_policy_passes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.fixture(root)
            summary = build(root, 'historical-replay')
            self.assertTrue(summary['suiteAccepted'])
            self.assertEqual(len(summary['cases'][1]['deviations']), 1)
            local = markdown(dict(summary, source={"commit": "abcd1234", "environment": "kind-local"}))
            self.assertIn("abcd1234", local)
            self.assertIn("kind.yaml", local)
            self.assertNotIn("aws-cleanup", local)
            text = markdown(summary)
            self.assertIn('không chạy thăm dò', text)
            self.assertIn('không có nghĩa mọi chính sách', text)
            self.assertIn('frontend-to-api', text)

    def test_verification_pass_cannot_hide_missing_case(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            runtime = self.fixture(root)
            (runtime / 'blocked/report.json').unlink()
            summary = build(root, 'runtime')
            self.assertFalse(summary['suiteAccepted'])
            self.assertIn('THIẾU BẰNG CHỨNG', markdown(summary))

    def test_malformed_report_is_rejected_without_hiding_other_cases(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            runtime = self.fixture(root)
            (runtime / 'open/report.json').write_text('{"relations":null,"summary":null}')
            summary = build(root, 'runtime')
            self.assertFalse(summary['suiteAccepted'])
            self.assertTrue(summary['cases'][0]['accepted'])

    def test_failure_and_table_values_are_escaped(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'failure.json').write_text(json.dumps({'error': '<script>|bad\nnext'}))
            text = markdown(build(root, 'runtime'))
            self.assertNotIn('<script>', text)
            self.assertIn('&lt;script&gt;&#124;bad next', text)

    def test_duration_rejects_missing_and_negative_time(self):
        self.assertIsNone(elapsed(None, None))
        self.assertIsNone(elapsed('2026-11-12T12:00:02+00:00', '2026-11-12T12:00:01+00:00'))
        self.assertEqual(elapsed('2026-11-12T12:00:01+00:00', '2026-11-12T12:00:03+00:00'), 2)

    def test_runtime_requires_fresh_post_restore_evidence_in_order(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            runtime = self.fixture(root)
            self.assertFalse(build(root, 'runtime')['suiteAccepted'])
            path = runtime / 'verification.json'
            data = json.loads(path.read_text())
            data.update(restoredBaselineProbed=True, restoreCheck={'passed': True})
            data['steps'].extend([{'step': 'restore-baseline', 'exitCode': 0},
                                  {'step': 'probe-restored', 'exitCode': 0}])
            path.write_text(json.dumps(data))
            self.assertFalse(build(root, 'runtime')['suiteAccepted'])
            for name in (*EXPECTED, 'restored'):
                folder = runtime / name
                folder.mkdir(exist_ok=True)
                report = report_for('baseline' if name == 'restored' else name)
                report['runId'] = name
                (folder / 'report.json').write_text(json.dumps(report))
            self.assertTrue(build(root, 'runtime')['suiteAccepted'])
            data['steps'][-2:] = reversed(data['steps'][-2:])
            path.write_text(json.dumps(data))
            self.assertFalse(build(root, 'runtime')['suiteAccepted'])

    def test_bootstrap_times_are_optional_and_separate(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.fixture(root)
            folder = root / 'evidence/bootstrap'
            folder.mkdir()
            path = folder / 'cluster-timing.json'
            for data in ({}, {'startNs': 1, 'kindEndNs': 2},
                         {'startNs': 3, 'kindEndNs': 2, 'readyEndNs': 4},
                         {'startNs': True, 'kindEndNs': 2, 'readyEndNs': 4}):
                path.write_text(json.dumps(data))
                result = build(root, 'historical-replay')
                self.assertIsNone(result['clusterTiming'])
                self.assertTrue(result['suiteAccepted'])
            path.write_text(json.dumps({'startNs': 1000000000, 'kindEndNs': 2250000000,
                                        'readyEndNs': 6000000000}))
            result = build(root, 'historical-replay')
            self.assertEqual(result['clusterTiming'], {'kindSeconds': 1.25,
                             'ciliumAndReadinessSeconds': 3.75, 'clusterCreationSeconds': 5.0})
            self.assertIn('5.0', markdown(result))
            self.assertTrue(result['suiteAccepted'])

    def test_changed_policy_is_identified_without_affecting_verdict(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.fixture(root)
            path = 'examples/runtime/blocked.yaml'
            (root / 'pr-source.json').write_text(json.dumps({
                'suite': 'regression', 'fixtureScope': {'changedFromBase': [path]}}))
            summary = build(root, 'historical-replay')
            self.assertTrue(summary['suiteAccepted'])
            self.assertIn(path, markdown(summary))
