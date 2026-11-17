from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.pr_gate import validate, decision


class PrGateTests(unittest.TestCase):
    def test_remediation_gate_requires_both_cases_and_restore(self):
        cleanup = {'exported': True, 'artifactId': '123', 'instances': [{'state': 'terminated'}]}
        report = {'passed': True, 'namespaceDeleted': True, 'cases': [
            {'case': name, 'accepted': True, 'restored': True} for name in ('blocked', 'open')]}
        for broken in (False, True):
            candidate = deepcopy(report)
            if broken:
                candidate['cases'][0]['restored'] = False
            with patch('scripts.pr_gate.read', side_effect=[cleanup, candidate]), \
                 patch('scripts.pr_gate.build', return_value={'suiteAccepted': False}):
                state, _ = decision('success', 'a' * 40, {'headSha': 'a' * 40}, Path('.'))
                self.assertEqual(state, 'failure' if broken else 'success')

    def setUp(self):
        self.sha = 'a' * 40
        self.pr = {'state': 'open', 'base': {'ref': 'main'},
                   'head': {'sha': self.sha, 'repo': {'full_name': 'hutusnov/KLTN'}}}

    def test_only_current_same_repository_open_pr_is_eligible(self):
        validate(self.pr, 'hutusnov/KLTN', self.sha)
        for change in ('fork', 'closed', 'base', 'head'):
            pr = deepcopy(self.pr)
            if change == 'fork': pr['head']['repo']['full_name'] = 'other/KLTN'
            if change == 'closed': pr['state'] = 'closed'
            if change == 'base': pr['base']['ref'] = 'other'
            if change == 'head': pr['head']['sha'] = 'b' * 40
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate(pr, 'hutusnov/KLTN', self.sha)

    def test_bad_sha_is_not_a_git_argument(self):
        for sha in ('HEAD', '--help', 'a' * 7, 'a' * 40 + ';whoami'):
            with self.subTest(sha=sha), self.assertRaises(ValueError):
                validate(self.pr, 'hutusnov/KLTN', sha)

    def test_new_commit_is_not_given_old_success(self):
        with tempfile.TemporaryDirectory() as directory:
            state, _ = decision('success', 'b' * 40, {'headSha': self.sha}, Path(directory))
            self.assertEqual(state, 'error')

    def test_status_requires_runtime_evidence_and_cleanup(self):
        valid_cleanup = {'exported': True, 'artifactId': '123', 'instances': [{'state': 'terminated'}]}
        with patch('scripts.pr_gate.read', return_value=valid_cleanup), \
             patch('scripts.pr_gate.build', return_value={'suiteAccepted': True}):
            self.assertEqual(decision('success', self.sha, {'headSha': self.sha}, Path('.'))[0], 'success')
            self.assertEqual(decision('failure', self.sha, {'headSha': self.sha}, Path('.'))[0], 'failure')
        with patch('scripts.pr_gate.read', return_value=valid_cleanup), \
             patch('scripts.pr_gate.build', return_value={'suiteAccepted': False}):
            self.assertEqual(decision('success', self.sha, {'headSha': self.sha}, Path('.'))[0], 'failure')
        with patch('scripts.pr_gate.read', return_value={}), \
             patch('scripts.pr_gate.build', return_value={'suiteAccepted': True}):
            self.assertEqual(decision('success', self.sha, {'headSha': self.sha}, Path('.'))[0], 'failure')
