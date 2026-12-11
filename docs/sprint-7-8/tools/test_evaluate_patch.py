"""Synthetic artifact tests only: these are not Kubernetes experiments."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from evaluate_patch import ROOT, audit, summarize
from netpolguard.documents import load_document
from netpolguard.remediation.core import policy, propose_rule


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        tam = load_document(ROOT / 'examples/runtime/tam.yaml')
        current = load_document(ROOT / 'examples/runtime/blocked.yaml')
        target = {'relationId': 'frontend-to-api', 'source': 'frontend', 'destination': 'api',
                  'port': 8080, 'protocol': 'TCP', 'classification': 'under-permission'}
        with patch('netpolguard.remediation.core.context', return_value=({}, policy(current), target)):
            proposal = propose_rule(tam, {}, current, target['relationId'])
        self.write('tam.json', tam)
        self.write('proposal.json', proposal)
        self.write('verification.json', {'candidateSha256': proposal['afterSha256'],
            'targetRelationId': target['relationId'], 'apiAccepted': True, 'restored': True,
            'accepted': True, 'completeEvidence': True, 'humanReviewRequired': True,
            'restoredStateProbed': False})
        for phase in ('before', 'after'):
            rows = [{'relationId': r['id'], 'classification': 'under-permission'
                if phase == 'before' and r['id'] == target['relationId'] else 'match'} for r in tam['relations']]
            code = 1 if phase == 'before' else 0
            self.write(phase + '/report.json', {'executionMode': 'runtime', 'runtimeExecuted': True,
                'runtimeStatus': 'complete', 'strategy': 'full-matrix', 'exitCode': code,
                'orchestration': {'exitCode': code}, 'summary': {'totalRelations': len(rows),
                'fullyObservedRelations': len(rows), 'untested': 0, 'inconclusive': 0}, 'relations': rows})
        self.record = {'id': 'unit-1', 'caseId': 'unit-case', 'method': 'rule-based',
            'evidenceKind': 'unit', 'independentReview': False, 'verificationDir': '.'}

    def write(self, name, obj):
        p = self.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(obj), encoding='utf-8')

    def modify(self, name, fn):
        obj = json.loads((self.root / name).read_text())
        fn(obj)
        self.write(name, obj)

    def test_consistent_unit_files_never_enter_main_metrics(self):
        row = audit(self.record, self.root)
        self.assertEqual(row['status'], 'accepted-artifacts')
        self.assertFalse(row['mainEligible'])
        self.assertIsNone(summarize([row])['rule-based']['conditionalAcceptedRate'])

    def test_missing_after_is_unverified(self):
        (self.root / 'after/report.json').unlink()
        self.assertEqual(audit(self.record, self.root)['status'], 'unverified')

    def test_duplicate_relation_fails_even_with_good_summary(self):
        self.modify('after/report.json', lambda x: x['relations'].append(deepcopy(x['relations'][0])))
        self.assertFalse(audit(self.record, self.root)['checks']['afterComplete'])

    def test_new_drift_rejects_target_only_success(self):
        self.modify('after/report.json', lambda x: x['relations'][1].update(classification='over-permission'))
        row = audit(self.record, self.root)
        self.assertTrue(row['checks']['targetFixed'])
        self.assertFalse(row['checks']['noNewDrift'])
        self.assertEqual(row['status'], 'rejected-artifacts')

    def test_inconclusive_not_pass(self):
        self.modify('after/report.json', lambda x: x['summary'].update(inconclusive=1))
        self.assertFalse(audit(self.record, self.root)['checks']['afterComplete'])

    def test_restore_failure_rejected(self):
        self.modify('verification.json', lambda x: x.update(restored=False))
        self.assertEqual(audit(self.record, self.root)['status'], 'rejected-artifacts')

    def test_candidate_hash_bound(self):
        self.modify('verification.json', lambda x: x.update(candidateSha256='wrong'))
        self.assertFalse(audit(self.record, self.root)['checks']['candidateBound'])

    def test_review_flag_without_file_not_eligible(self):
        self.record.update(evidenceKind='independent-runtime', independentReview=True, reviewArtifact='absent.json')
        row = audit(self.record, self.root)
        self.assertFalse(row['mainEligible'])
        self.assertEqual(row['status'], 'unverified')

    def test_path_escape_rejected(self):
        self.record['verificationDir'] = '..'
        self.assertEqual(audit(self.record, self.root)['status'], 'unverified')

    def test_method_mismatch_rejected(self):
        self.record['method'] = 'model-import'
        self.assertFalse(audit(self.record, self.root)['checks']['methodMatches'])


if __name__ == '__main__':
    unittest.main()
