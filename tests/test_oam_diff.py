from contextlib import redirect_stdout
from copy import deepcopy
from importlib.resources import files
import io
import json
from pathlib import Path
import unittest

from jsonschema import Draft202012Validator
from netpolguard.cli import main
from netpolguard.tam import load_tam
from netpolguard.oam import load_oam, tam_digest, validate_oam
from netpolguard.diff import compare, render_markdown

ROOT = Path(__file__).resolve().parents[1]


class OamDiffTests(unittest.TestCase):
    def setUp(self):
        self.tam = load_tam(ROOT / 'examples/tam/minimal.yaml')
        self.oam = load_oam(ROOT / 'examples/oam/match.json')

    def report(self):
        return compare(self.tam, self.oam)

    def outcomes(self, probe, outcome):
        for attempt in self.oam['attempts']:
            if attempt['probeId'] == probe:
                attempt['outcome'] = outcome

    def codes(self):
        return {i.code for i in validate_oam(self.oam, self.tam)}

    def test_schema_example_and_nonmutation(self):
        Draft202012Validator.check_schema(json.loads(files('netpolguard.oam').joinpath('oam-v1alpha1.schema.json').read_text()))
        before = deepcopy(self.oam)
        self.assertEqual(validate_oam(self.oam, self.tam), [])
        self.assertEqual(self.report()['status'], 'pass')
        self.assertEqual(self.report()['summary']['match'], 2)
        self.assertEqual(self.oam, before)

    def test_under_and_over_permission(self):
        self.outcomes('probe-1', 'timeout')
        self.outcomes('probe-2', 'connected')
        report = self.report()
        self.assertEqual(report['exitCode'], 1)
        self.assertEqual(report['summary']['under-permission'], 1)
        self.assertEqual(report['summary']['over-permission'], 1)

    def test_mixed_attempts_are_not_majority_vote(self):
        self.oam['attempts'][0]['outcome'] = 'timeout'
        self.assertEqual(self.report()['status'], 'inconclusive')
        self.assertEqual(self.report()['exitCode'], 3)

    def test_missing_attempt_is_inconclusive(self):
        self.oam['attempts'].pop(0)
        self.assertEqual(self.report()['summary']['inconclusive'], 1)
        self.assertEqual(self.report()['summary']['coverage'], 0.5)

    def test_missing_relation_never_passes_even_when_full_mode_claimed(self):
        self.oam['plan'].pop()
        self.oam['attempts'] = self.oam['attempts'][:2]
        report = self.report()
        self.assertEqual(report['summary']['untested'], 1)
        self.assertEqual(report['exitCode'], 3)
        self.oam['strategy'] = 'change-aware'
        self.assertEqual(self.report()['exitCode'], 3)

    def test_empty_plan_has_zero_coverage(self):
        self.oam['plan'] = []
        self.oam['attempts'] = []
        self.assertEqual(self.report()['summary']['coverage'], 0)
        self.assertEqual(self.report()['exitCode'], 3)

    def test_failed_controls_and_application_errors_are_not_deny(self):
        for outcome in ['timeout', 'connected', 'error', 'refused']:
            with self.subTest(outcome=outcome):
                self.outcomes('probe-1', outcome)
                for attempt in self.oam['attempts'][:2]:
                    attempt['checks']['listenerVerified'] = False
                    attempt['reason'] = 'HTTP 503 or missing listener is not policy denial'
                self.assertEqual(self.report()['exitCode'], 3)

    def test_refused_or_error_is_inconclusive_with_controls(self):
        for outcome in ['refused', 'error']:
            self.outcomes('probe-1', outcome)
            self.assertEqual(self.report()['exitCode'], 3)

    def test_known_drift_not_masked_by_other_incomplete_probe(self):
        extra = deepcopy(self.oam['plan'][0])
        extra['id'] = 'probe-extra'
        extra['destination']['uid'] = 'another-backend'
        self.oam['plan'].append(extra)  # No attempts for this endpoint.
        self.outcomes('probe-1', 'timeout')
        report = self.report()
        self.assertEqual(report['status'], 'drift')
        self.assertEqual(report['summary']['under-permission'], 1)
        self.assertEqual(report['summary']['coverage'], 0.5)

    def test_udp_silence_is_inconclusive_but_response_allows(self):
        self.tam['relations'][0]['protocol'] = 'UDP'
        self.oam['metadata']['tamSha256'] = tam_digest(self.tam)
        self.oam['plan'][0]['protocol'] = 'UDP'
        self.outcomes('probe-1', 'timeout')
        self.assertEqual(self.report()['exitCode'], 3)
        self.outcomes('probe-1', 'response')
        self.assertEqual(self.report()['exitCode'], 0)
        self.outcomes('probe-1', 'connected')
        self.assertIn('outcome.protocol', self.codes())

    def test_tam_hash_binds_content_not_only_revision(self):
        self.tam['relations'][0]['expected'] = 'deny'
        self.assertIn('tam.mismatch', self.codes())
        self.assertEqual(self.report()['exitCode'], 2)
        reordered = dict(reversed(list(self.tam.items())))
        self.assertEqual(tam_digest(reordered), tam_digest(self.tam))

    def test_plan_and_attempt_references(self):
        self.oam['plan'][0]['relationId'] = 'missing'
        self.oam['attempts'][0]['probeId'] = 'missing'
        self.assertIn('reference.dangling', self.codes())

    def test_duplicate_probes_attempts_and_out_of_range(self):
        self.oam['plan'].append(deepcopy(self.oam['plan'][0]))
        self.oam['attempts'].append(deepcopy(self.oam['attempts'][0]))
        self.oam['attempts'][1]['number'] = 9
        self.assertTrue({'probe.duplicate', 'probe.duplicate_target', 'attempt.duplicate', 'attempt.range'} <= self.codes())

    def test_identity_and_connection_mismatch(self):
        self.oam['plan'][0]['source']['namespace'] = 'wrong'
        self.oam['plan'][0]['destination']['ip'] = 'not-an-ip'
        self.oam['plan'][0]['port'] = 80
        self.assertTrue({'identity.namespace', 'identity.ip', 'connection.mismatch'} <= self.codes())

    def test_bad_timestamps_and_time_order(self):
        self.oam['attempts'][0]['finishedAt'] = '2026-02-30T00:00:00Z'
        self.assertIn('time.invalid', self.codes())
        self.oam['attempts'][0]['finishedAt'] = '2025-01-01T00:00:00Z'
        self.assertIn('time.order', self.codes())
        self.oam['attempts'][0]['finishedAt'] = '2026-01-01T00:00:00'
        self.assertTrue(any(c.startswith('schema.') for c in self.codes()))

    def test_invalid_input_is_report_not_crash(self):
        for value in [None, [], {}, {'attempts': float('nan')}]:
            self.assertEqual(compare(self.tam, value)['exitCode'], 2)
        self.assertEqual(compare({}, self.oam)['exitCode'], 2)

    def test_markdown_keeps_lifecycle_failure_separate(self):
        report = dict(self.report(), executionMode="runtime", runtimeExecuted=True,
                      runtimeStatus="failed", orchestration={"exitCode": 3})
        text = render_markdown(report)
        self.assertIn("Probe command: **failed** (exit code: 3)", text)
        self.assertIn("Connectivity comparison: **pass** (code: 0)", text)
        self.assertNotIn("offline validation", text)
        self.assertIn("offline validation", render_markdown(self.report()))

    def test_order_independent_and_markdown(self):
        before = self.report()
        self.oam['plan'].reverse()
        self.oam['attempts'].reverse()
        self.assertEqual(self.report(), before)
        self.assertIn('match', render_markdown(before))
        invalid = {'status': 'invalid', 'exitCode': 2, 'issues': [{'path': '', 'code': 'x', 'message': '<x>|a\nb'}]}
        self.assertIn('&lt;x&gt;&#124;a b', render_markdown(invalid))

    def test_cli_json_markdown_and_file_error(self):
        for format in ['json', 'markdown']:
            out = io.StringIO()
            with redirect_stdout(out):
                code = main(['diff', '--tam', str(ROOT / 'examples/tam/minimal.yaml'),
                             '--oam', str(ROOT / 'examples/oam/match.json'), '--format', format])
            self.assertEqual(code, 0)
            self.assertTrue(out.getvalue())
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(['diff', '--tam', str(ROOT / 'missing.json'), '--oam', 'missing.json'])
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(out.getvalue())['status'], 'invalid')


if __name__ == '__main__':
    unittest.main()
