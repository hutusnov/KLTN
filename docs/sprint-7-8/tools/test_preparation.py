"""Preparation tests with historical inputs; no inference and no runtime measurements."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from prepare_cohort import ROOT, build


class PreparationTests(unittest.TestCase):
    def test_cohort_is_bound_and_not_claimed_independent(self):
        data = build()
        self.assertEqual(len(data['cases']), 12)
        self.assertEqual(len(data['attempts']), 24)
        self.assertEqual(len(data['inputSha256']), 12)
        self.assertTrue(all(not c['runtimeExecuted'] and not c['baselineVerified'] for c in data['cases']))
        self.assertTrue(all(not c['independentReview'] for c in data['attempts']))

    def test_unsupported_open_rule_is_retained(self):
        unsupported = [c for c in build()['cases'] if not c['policySubsetSupported']]
        self.assertEqual(len(unsupported), 2)
        self.assertTrue(all(c['mutation'] == 'extra-open-rule' for c in unsupported))

    def request_command(self, output, path='examples/runtime/blocked.yaml'):
        folder = ROOT / 'docs/sprint-7-8/evidence/historical-44660099443/blocked'
        return [sys.executable, str(ROOT / 'docs/sprint-7-8/tools/prepare_request.py'),
            '--tam', str(folder / 'tam.json'), '--oam', str(folder / 'before/oam.json'),
            '--policy', str(folder / 'original-policy.json'), '--relation', 'frontend-to-api',
            '--base', '417010c3', '--head', '417010c3', '--paths', path, '--output', str(output)]

    def test_request_binds_inputs_without_inference_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / 'out'
            command = self.request_command(output)
            first = subprocess.run(command, capture_output=True, timeout=30)
            self.assertEqual(first.returncode, 0, first.stderr)
            raw = (output / 'request.json').read_bytes()
            request = json.loads(raw)
            self.assertEqual(request['changeContext']['gitDiff'], '')
            self.assertEqual(len(request['changeContext']['headCommit']), 40)
            self.assertFalse(json.loads((output / 'preparation.json').read_text())['modelInvoked'])
            second = subprocess.run(command, capture_output=True, timeout=30)
            self.assertNotEqual(second.returncode, 0)
            self.assertEqual((output / 'request.json').read_bytes(), raw)

    def test_request_refuses_path_escape_before_creating_output(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / 'out'
            r = subprocess.run(self.request_command(output, '../outside'), capture_output=True, timeout=30)
            self.assertNotEqual(r.returncode, 0)
            self.assertFalse(output.exists())


if __name__ == '__main__':
    unittest.main()
