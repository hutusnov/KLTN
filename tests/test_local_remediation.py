import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from netpolguard.remediation.local import endpoint_url, generate, NoRedirect


class LocalRemediationTests(unittest.TestCase):
    def test_auto_prefers_rule_without_calling_model(self):
        from netpolguard.remediation.__main__ import main
        with tempfile.TemporaryDirectory() as temp, \
             patch('netpolguard.remediation.__main__.load_document', return_value={}), \
             patch('netpolguard.remediation.core.context'), \
             patch('netpolguard.remediation.__main__.propose_rule', return_value={'after': {}}) as rule, \
             patch('netpolguard.remediation.local.generate') as model:
            code = main(['auto', '--tam', 'tam', '--oam', 'oam', '--policy', 'policy',
                         '--relation', 'target', '--output', temp + '/result'])
            self.assertEqual(code, 0)
            rule.assert_called_once()
            model.assert_not_called()

    def test_auto_rejects_invalid_context_before_fallback(self):
        from netpolguard.remediation.__main__ import main
        with patch('netpolguard.remediation.__main__.load_document', return_value={}), \
             patch('netpolguard.remediation.core.context', side_effect=ValueError('Invalid TAM')), \
             patch('netpolguard.remediation.local.generate') as model:
            code = main(['auto', '--tam', 'tam', '--oam', 'oam', '--policy', 'policy',
                         '--relation', 'target', '--model', 'test:1b', '--output', 'unused'])
            self.assertEqual(code, 2)
            model.assert_not_called()

    def test_only_explicit_loopback_allowed(self):
        self.assertEqual(endpoint_url('http://127.0.0.1:11439/'), 'http://127.0.0.1:11439')
        for url in ('https://example.com', 'http://localhost:80', 'http://127.0.0.1',
                    'http://127.0.0.1:80/api', 'http://user@127.0.0.1:80', 'http://127.0.0.1:80?x=1'):
            with self.subTest(url=url), self.assertRaises(ValueError):
                endpoint_url(url)
        with self.assertRaises(ValueError):
            NoRedirect().redirect_request(None, None, 302, '', {}, 'https://remote.example')

    def exercise(self, response, remote=False, rejection=None, thinking=False):
        replies = [{'models': [{'name': 'test:1b', 'digest': 'sha256:test'}]},
                   {'remote_host': 'example.com'} if remote else {'details': {'family': 'test'},
                                                                 'capabilities': ['thinking'] if thinking else []},
                   {'version': 'test'}, response]
        with tempfile.TemporaryDirectory() as temp, \
             patch('netpolguard.remediation.local.model_request', return_value={'tam': {}}), \
             patch('netpolguard.remediation.local.response_schema', return_value={}), \
             patch('netpolguard.remediation.local.exchange', side_effect=replies) as exchange, \
             patch('netpolguard.remediation.local.candidate', return_value={'before': {}, 'after': {'kind': 'NetworkPolicy'}},
                   side_effect=rejection), \
             patch('netpolguard.remediation.local.lost_declared_grants', return_value=[]), \
             patch('netpolguard.remediation.local.unwanted_declared_grants', return_value=[]):
            dest = Path(temp) / 'run'
            result = generate({}, {}, {}, 'target', 'test:1b', 'http://127.0.0.1:11439', dest)
            saved = {p.name: p.read_text() for p in dest.iterdir()}
            calls = exchange.call_args_list
        return result, saved, calls

    def test_valid_output_is_prepared_but_never_runtime_verified(self):
        response = {'done': True, 'done_reason': 'stop', 'prompt_eval_count': 123, 'eval_count': 45,
                    'message': {'content': json.dumps({'explanation': 'fix', 'policy': {}})}}
        result, saved, calls = self.exercise(response)
        self.assertEqual(result['status'], 'prepared-unverified')
        self.assertFalse(result['runtimeExecuted'])
        self.assertIsNone(result['kubernetesAccepted'])
        self.assertIsNone(result['targetFixed'])
        self.assertTrue(result['policyValid'])
        self.assertIsNone(result['totalCostUsd'])
        self.assertEqual(result['usage']['eval_count'], 45)
        self.assertIn('proposal.json', saved)
        payload = calls[-1].args[2]
        self.assertEqual(payload['keep_alive'], 0)
        self.assertEqual(payload['options']['num_predict'], 2048)
        self.assertEqual(payload['options']['num_ctx'], 4096)
        self.assertNotIn('tools', payload)

    def test_truncated_or_invalid_output_is_preserved_and_rejected(self):
        for reason, content in [('length', '{}'), ('stop', 'not-json')]:
            result, saved, _ = self.exercise({'done': True, 'done_reason': reason, 'message': {'content': content}})
            self.assertEqual(result['status'], 'failed')
            self.assertIn('raw-response.json', saved)
            self.assertNotIn('proposal.json', saved)

    def test_remote_model_is_not_invoked(self):
        result, _, calls = self.exercise({}, remote=True)
        self.assertFalse(result['modelInvoked'])
        self.assertEqual(len(calls), 2)

    def test_thinking_model_uses_explicit_bounded_non_thinking_mode(self):
        response = {'done': True, 'done_reason': 'stop',
                    'message': {'content': '{"explanation":"fix","policy":{}}'}}
        _, _, calls = self.exercise(response, thinking=True)
        self.assertIs(calls[-1].args[2]['think'], False)

    def test_policy_validator_rejection_is_recorded(self):
        response = {'done': True, 'done_reason': 'stop',
                    'message': {'content': '{"explanation":"fix","policy":{}}'}}
        result, saved, _ = self.exercise(response, rejection=ValueError('Scope changed'))
        self.assertEqual(result['error'], 'Scope changed')
        self.assertIn('response.json', saved)
        self.assertNotIn('proposal.json', saved)

    def test_output_contract_preserves_identity_but_not_a_fixed_answer(self):
        from copy import deepcopy
        from jsonschema import validate, ValidationError
        from netpolguard.documents import load_document
        from netpolguard.remediation.local import response_schema
        policy = load_document(Path(__file__).resolve().parents[1] / 'examples/runtime/baseline.yaml')
        schema = response_schema(policy)
        response = {'explanation': 'fix', 'policy': deepcopy(policy)}
        validate(response, schema)
        response['policy']['spec']['ingress'] = []
        validate(response, schema)  # Valid structure can still have wrong connectivity.
        response['policy']['metadata']['namespace'] = 'production'
        with self.assertRaises(ValidationError):
            validate(response, schema)

    def test_excessive_explanation_is_not_accepted(self):
        response = {'done': True, 'done_reason': 'stop', 'message': {'content': json.dumps({
            'explanation': 'x' * 601, 'policy': {}})}}
        result, saved, _ = self.exercise(response)
        self.assertEqual(result['status'], 'failed')
        self.assertNotIn('proposal.json', saved)
