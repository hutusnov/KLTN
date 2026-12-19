import json
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from netpolguard.remediation.__main__ import main
from netpolguard.remediation.screen import baseline_review


def policy(*ports):
    selector = {'matchLabels': {'app': 'api'}}
    rule = {'from': [{'podSelector': {'matchLabels': {'app': 'web'}}}], 'ports': list(ports)}
    return {'apiVersion': 'networking.k8s.io/v1', 'kind': 'NetworkPolicy',
            'metadata': {'name': 'test', 'namespace': 'demo'},
            'spec': {'podSelector': selector, 'policyTypes': ['Ingress'],
                     'ingress': [rule] if ports else []}}


class BaselineReviewTests(unittest.TestCase):
    def test_retained_in_merged_rule_and_default_tcp(self):
        udp = {'port': 8080, 'protocol': 'UDP'}
        result = baseline_review(policy({'port': 8080}), policy(udp),
                                 policy(udp, {'port': 8080, 'protocol': 'TCP'}))
        self.assertEqual(result['retainedOutsideBaseline'], [
            {'sourceMatchLabels': {'app': 'web'}, 'port': 8080, 'protocol': 'UDP'}])
        self.assertFalse(result['addedOutsideBaseline'] or result['missingFromBaselineSet'])
        self.assertFalse(result['effectiveAccessVerified'])

    def test_destination_and_identity(self):
        for field in ('namespace', 'name', 'selector'):
            base = policy()
            if field == 'selector':
                base['spec']['podSelector']['matchLabels']['app'] = 'other'
            else:
                base['metadata'][field] = 'other'
            with self.assertRaisesRegex(ValueError, 'identity'):
                baseline_review(base, policy(), policy())

    def test_screen_large_evidence_only(self):
        with TemporaryDirectory() as folder, redirect_stdout(StringIO()):
            root = Path(folder)
            for name, data in [('tam', {}), ('oam', {}), ('evidence', {'data': 'x' * 1100000}),
                               ('baseline-policy', policy({'port': 80})),
                               ('proposal', {'before': policy(), 'after': policy({'port': 81})})]:
                (root / (name + '.json')).write_text(json.dumps(data), encoding='utf8')
            args = ['screen', '--output', str(root / 'out')]
            for name in ('tam', 'oam', 'evidence', 'proposal', 'baseline-policy'):
                args.extend(['--' + name, str(root / (name + '.json'))])
            with patch('netpolguard.remediation.snapshot.assess',
                       return_value={'status': 'prepared-unverified'}):
                self.assertEqual(main(args), 0)
                result = json.loads((root / 'out/screen.json').read_text())['baselineReview']
                self.assertEqual(result['addedOutsideBaseline'][0]['port'], 81)
                self.assertEqual(result['missingFromBaselineSet'][0]['port'], 80)
                args[2] = str(root / 'other')
                args[-1] = str(root / 'evidence.json')
                self.assertEqual(main(args), 2)
                self.assertFalse((root / 'other').exists())
