"""Regression checks for independent controls and retained transport evidence."""
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

from netpolguard.runtime.controls import measured_socket, validate_controls
from netpolguard.runtime.core import ValidationError


class ControlTests(TestCase):
    def setUp(self):
        self.source = {'uid': 'source', 'name': 'source'}
        self.target = {'uid': 'target', 'name': 'target'}
        self.client = SimpleNamespace(controls=[], control_sources=[{'uid': 'witness'}],
            sentinels=[{'uid': 'sentinel'}], policy_drop=Mock(return_value={'flow': 'matched'}),
            control_config={'ports': {'TCP': {'allow': 8090, 'deny': 8091}}})

    def test_controls_are_independent_and_bracket_each_attempt(self):
        calls = []
        def socket(client, source, target, port, timeout, container, protocol):
            calls.append((source['uid'], target['uid'], port))
            return {'outcome': 'timeout' if port == 8091 else 'connected',
                    'startedAt': '2026-10-14T00:00:01+00:00', 'endedAt': '2026-10-14T00:00:02+00:00'}
        with patch('netpolguard.runtime.controls.socket', side_effect=socket):
            result = measured_socket(self.client, self.source, self.target, 8080, 1, 'probe', 'TCP')
        self.assertCountEqual(calls[:3], [('witness', 'target', 8080), ('source', 'sentinel', 8090),
            ('source', 'sentinel', 8091)])
        self.assertEqual(calls[3], ('source', 'target', 8080))
        self.assertCountEqual(calls[4:], [('witness', 'target', 8080), ('source', 'sentinel', 8090)])
        self.assertEqual(len(result['controlEvidence']['before']), 3)
        self.assertEqual(len(result['controlEvidence']['after']), 2)
        self.assertEqual(result['outcome'], 'connected')

    def test_failed_listener_retains_actual_socket_outcome(self):
        def socket(client, source, target, port, timeout, container, protocol):
            if source['uid'] == 'witness':
                raise ValidationError('listener unavailable')
            return {'outcome': 'timeout' if port == 8091 else 'connected',
                    'startedAt': '2026-10-14T00:00:01+00:00', 'endedAt': '2026-10-14T00:00:02+00:00'}
        with patch('netpolguard.runtime.controls.socket', side_effect=socket):
            result = measured_socket(self.client, self.source, self.target, 8080, 1, 'probe', 'TCP')
        self.assertEqual(result['outcome'], 'connected')
        self.assertFalse(result['controlEvidence']['before'][0]['healthy'])
        self.assertIn('listener unavailable', result['controlEvidence']['after'][0]['error'])

    def test_negative_control_requires_policy_verdict(self):
        self.client.policy_drop.return_value = None
        with patch('netpolguard.runtime.controls.socket', return_value={
                'outcome': 'timeout', 'startedAt': '2026-10-14T00:00:01+00:00', 'endedAt': '2026-10-14T00:00:02+00:00'}):
            result = measured_socket(self.client, self.source, self.target, 8080, 1, 'probe', 'TCP')
        self.assertFalse(result['controlEvidence']['before'][2]['healthy'])

    def test_invalid_control_config_rejected(self):
        for config in ({}, {'listenerSource': 'missing', 'sentinel': {}, 'ports': {}}):
            with self.assertRaises(ValidationError):
                validate_controls(config, {'control': {}})
