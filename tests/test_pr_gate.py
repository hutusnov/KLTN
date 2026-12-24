from copy import deepcopy
from pathlib import Path
import json
import os
import tempfile
import unittest
from unittest.mock import patch

from scripts.pr_gate import validate, decision, prepare, publish


class PrGateTests(unittest.TestCase):
    def test_remediation_success_cannot_substitute_for_regression(self):
        cleanup = {'exported': True, 'artifactId': '123', 'instances': [{'state': 'terminated'}]}
        result = {'passed': True, 'namespaceDeleted': True, 'cases': [
            {'case': name, 'accepted': True, 'restored': True} for name in ('blocked', 'open')]}
        with patch('scripts.pr_gate.read', side_effect=[cleanup, result]), patch(
                'scripts.pr_gate.build', return_value={'suiteAccepted': False, 'source': {'commit': self.sha}}):
            state, _ = decision('success', self.sha, self.metadata, Path('.'))
            self.assertEqual(state, 'failure')

    @patch('scripts.pr_gate.fixture_scope', return_value={'changedFromBase': []})
    def test_diagnostics_freeze_source_without_posting_status(self, scope):
        for suite in ('regression', 'remediation', 'remediation-model'):
            with self.subTest(suite=suite), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                metadata = root / 'meta.json'
                env = dict(GITHUB_REPOSITORY='hutusnov/KLTN', GITHUB_SHA='b'*40,
                           GITHUB_OUTPUT=str(root / 'outputs'))
                pr = dict(self.pr, base={'ref': 'main', 'sha': 'b'*40}, html_url='example')
                with patch.object(os, "environ", dict(os.environ, **env)), patch('scripts.pr_gate.api', return_value=pr), \
                     patch('scripts.pr_gate.status') as status, patch('subprocess.run'), \
                     patch('subprocess.check_output', return_value=self.sha):
                    prepare(2, self.sha, metadata, suite)
                    saved = json.loads(metadata.read_bytes())
                    self.assertEqual(saved['suite'], suite)
                    self.assertIn('source_ref=' + self.sha, (root / 'outputs').read_text())
                    if suite == 'regression':
                        scope.assert_called_once_with('b'*40, self.sha)
                        self.assertIn('fixtureScope', saved)
                        status.assert_called_once()
                    else:
                        self.assertEqual(decision('success', self.sha, saved, root)[0], 'error')
                        with self.assertRaises(ValueError):
                            publish(metadata, root, 'success')
                        status.assert_not_called()

    def test_unidentified_suite_cannot_publish(self):
        self.assertEqual(decision('success', self.sha, {'headSha': self.sha}, Path('.'))[0], 'error')

    def setUp(self):
        self.sha = 'a' * 40
        self.metadata = {'headSha': self.sha, 'suite': 'regression'}
        self.pr = {'state': 'open', 'base': {'ref': 'main'},
                   'head': {'sha': self.sha, 'repo': {'full_name': 'hutusnov/KLTN'}}}

    def test_publish_rechecks_pr_after_evidence_replay(self):
        repo = 'hutusnov/KLTN'
        original = dict(self.pr, base=dict(ref='main', sha='b' * 40))
        metadata = dict(self.metadata, number=2, baseSha='b' * 40, repository=repo)
        for change in ('unchanged', 'base', 'head', 'closed', 'target', 'fork'):
            latest = deepcopy(original)
            if change == 'base':
                latest['base']['sha'] = 'c' * 40
            if change == 'head':
                latest['head']['sha'] = 'd' * 40
            if change == 'closed':
                latest['state'] = 'closed'
            if change == 'target':
                latest['base']['ref'] = 'release'
            if change == 'fork':
                latest['head']['repo']['full_name'] = 'other/KLTN'
            with (self.subTest(change=change), tempfile.TemporaryDirectory() as folder,
                  patch.object(os, "environ", dict(os.environ, GITHUB_REPOSITORY=repo)),
                  patch('scripts.pr_gate.api', side_effect=[original, latest]) as api,
                  patch('scripts.pr_gate.decision', return_value=('success', 'ok')),
                  patch('scripts.pr_gate.status', return_value={'id': 7}) as post):
                root = Path(folder)
                path = root / 'metadata.json'
                path.write_text(json.dumps(metadata))
                self.assertEqual(publish(path, root, 'success'), int(change != 'unchanged'))
                self.assertEqual(api.call_count, 2)
                state = 'success' if change == 'unchanged' else 'error'
                self.assertEqual(post.call_args.args[:2], (self.sha, state))
                receipt = json.loads((root / 'pr-status.json').read_bytes())
                self.assertEqual(receipt['observedBaseSha'], latest['base']['sha'])
                self.assertEqual(receipt['observedHeadSha'], latest['head']['sha'])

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
            state, _ = decision('success', 'b' * 40, self.metadata, Path(directory))
            self.assertEqual(state, 'error')

    def test_evidence_from_wrong_commit_cannot_pass(self):
        cleanup = {'exported': True, 'artifactId': '123', 'instances': [{'state': 'terminated'}]}
        for source in ({}, {'commit': 'b' * 40}):
            with patch('scripts.pr_gate.read', return_value=cleanup), patch(
                    'scripts.pr_gate.build', return_value={'suiteAccepted': True, 'source': source}):
                self.assertEqual(decision('success', self.sha, self.metadata, Path('.'))[0], 'error')

    def test_status_requires_runtime_evidence_and_cleanup(self):
        valid_cleanup = {'exported': True, 'artifactId': '123', 'instances': [{'state': 'terminated'}]}
        with patch('scripts.pr_gate.read', return_value=valid_cleanup), \
             patch('scripts.pr_gate.build', return_value={'suiteAccepted': True, 'source': {'commit': self.sha}}):
            with patch('scripts.pr_gate.replay_suite', return_value=True), patch('scripts.pr_gate.archive_matches', return_value=True):
                self.assertEqual(decision('success', self.sha, self.metadata, Path('.'))[0], 'success')
            with patch('scripts.pr_gate.replay_suite', return_value=False):
                self.assertEqual(decision('success', self.sha, self.metadata, Path('.'))[0], 'failure')
            self.assertEqual(decision('failure', self.sha, self.metadata, Path('.'))[0], 'failure')
        with patch('scripts.pr_gate.read', return_value=valid_cleanup), \
             patch('scripts.pr_gate.build', return_value={'suiteAccepted': False, 'source': {'commit': self.sha}}):
            self.assertEqual(decision('success', self.sha, self.metadata, Path('.'))[0], 'failure')
        with patch('scripts.pr_gate.read', return_value={}), \
             patch('scripts.pr_gate.build', return_value={'suiteAccepted': True, 'source': {'commit': self.sha}}):
            self.assertEqual(decision('success', self.sha, self.metadata, Path('.'))[0], 'failure')

class EvidenceReplayTests(unittest.TestCase):
    def test_replay_requires_tam_oam_and_consistent_report(self):
        from netpolguard.documents import load_document
        from netpolguard.diff import compare
        from scripts.pr_gate import replay_case

        examples = Path(__file__).resolve().parents[1] / 'examples'
        tam = load_document(examples / 'tam/minimal.yaml')
        oam = load_document(examples / 'oam/match.json')
        report = compare(tam, oam)
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / 'tam.json').write_text(json.dumps(tam))
            (root / 'report.json').write_text(json.dumps(report))
            self.assertFalse(replay_case(root, tam))
            (root / 'oam.json').write_text(json.dumps(oam))
            self.assertTrue(replay_case(root, tam))
            self.assertFalse(replay_case(root, {}))
            report['summary']['attemptCount'] += 1
            (root / 'report.json').write_text(json.dumps(report))
            self.assertFalse(replay_case(root, tam))

    def test_restored_evidence_is_required(self):
        from scripts.pr_gate import replay_suite
        with patch('scripts.pr_gate.replay_case', side_effect=[True, True, True, False]) as replay:
            self.assertFalse(replay_suite(Path('.')))
            self.assertEqual([c.args[0].name for c in replay.call_args_list],
                             ['baseline', 'blocked', 'open', 'restored'])

    def test_fixture_comparison_checks_all_seven_paths(self):
        from scripts.pr_gate import FIXTURE, fixture_scope
        def tree(changed):
            return ''.join('100644 blob ' + ('c' if p == changed else 'a') * 40 + '\t' + p + '\n'
                           for p in FIXTURE)
        path = 'examples/runtime/baseline.yaml'
        with patch('subprocess.check_output', side_effect=[tree(None), tree(path)]):
            scope = fixture_scope('1'*40, '2'*40)
        self.assertEqual(scope['changedFromBase'], [path])
        self.assertEqual(len(scope['headBlobs']), 7)
        for broken in ('', tree(None).replace('100644', '120000', 1)):
            with patch('subprocess.check_output', return_value=broken), self.assertRaises(ValueError):
                fixture_scope('1'*40, '2'*40)
