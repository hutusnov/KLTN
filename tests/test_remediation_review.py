import json
from pathlib import Path
import unittest

from netpolguard.documents import load_document
from scripts.run_remediation_lab import review_text


class ReviewTests(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1] / 'examples/runtime'
        request = load_document(root / 'model-proposals/blocked/inference-request.json')
        self.tam = json.loads(request['messages'][1]['content'])['tam']
        self.proposal = load_document(root / 'model-proposals/blocked/proposal.json')
        self.target = self.proposal['targetRelationId']
        self.result = dict(candidateSha256=self.proposal['afterSha256'], targetRelationId=self.target,
                           accepted=True, status='verified-suggestion', exitCode=0, newDrift=[],
                           apiAccepted=True, targetFixed=True, completeEvidence=True,
                           allIntentRestored=True, restored=True, restoredStateProbed=True,
                           restoredStateMatches=True)

    def render(self, **changes):
        return review_text(self.proposal, {**self.result, **changes}, self.tam, self.target)

    def test_review(self):
        text = self.render()
        for fragment in ('Đã xác minh', '--- before.yaml', '+++ after.yaml', self.target,
                         self.proposal['afterSha256'], 'Cần người duyệt'):
            self.assertIn(fragment, text)

    def test_incomplete(self):
        for change in [dict(restoredStateMatches=False), dict(newDrift=['other']),
                       dict(accepted=False), dict(completeEvidence=False), dict(exitCode=1)]:
            self.assertIn('Chưa xác minh thành công', self.render(**change))

    def test_foreign_result(self):
        for change in [dict(candidateSha256='other'), dict(targetRelationId='other')]:
            with self.assertRaisesRegex(ValueError, 'binding mismatch'):
                self.render(**change)
