import json
from pathlib import Path
import tempfile
import unittest

from scripts.render_ci_summary import build, markdown, elapsed
from scripts.run_s2_lab import EXPECTED


class CiSummaryTests(unittest.TestCase):
    def fixture(self, root):
        runtime = root / 'evidence/runtime'
        runtime.mkdir(parents=True)
        steps = []
        for name, labels in EXPECTED.items():
            path = runtime / name
            path.mkdir()
            code = 0 if name == 'baseline' else 1
            report = {'exitCode': code, 'executionMode': 'runtime', 'runtimeExecuted': True,
                      'runtimeStatus': 'complete', 'orchestration': {'exitCode': code},
                      'relations': [{'relationId': k, 'classification': v} for k, v in labels.items()],
                      'summary': {'totalRelations': 3, 'fullyObservedRelations': 3, 'untested': 0,
                                  'inconclusive': 0, 'plannedProbes': 6, 'attemptCount': 18,
                                  **{k: list(labels.values()).count(k) for k in ('match', 'over-permission', 'under-permission')}}}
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
