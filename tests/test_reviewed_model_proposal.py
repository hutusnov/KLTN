import json
from pathlib import Path
import shutil
import tempfile
import unittest

from scripts.run_remediation_lab import copy_reviewed_proposal

FIXTURES = Path(__file__).resolve().parents[1] / 'examples/runtime/model-proposals'


class ReviewedProposalTests(unittest.TestCase):
    def prepare(self, root):
        shutil.copytree(FIXTURES, root / 'inputs')
        request = json.loads((FIXTURES / 'blocked/inference-request.json').read_text())
        tam = json.loads(request['messages'][1]['content'])['tam']
        (root / 'tam.json').write_text(json.dumps(tam))

    def test_accepts_bound_real_model_proposal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.prepare(root)
            copy_reviewed_proposal(root / 'inputs', 'blocked', 'frontend-to-api', root / 'output', root / 'tam.json')
            self.assertTrue((root / 'output/raw-response.json').exists())

    def test_rejects_substituted_response(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.prepare(root)
            path = root / 'inputs/blocked/raw-response.json'
            raw = json.loads(path.read_text())
            response = json.loads(raw['message']['content'])
            response['policy']['spec']['ingress'] = []
            raw['message']['content'] = json.dumps(response)
            path.write_text(json.dumps(raw))
            with self.assertRaisesRegex(ValueError, 'differs from model response'):
                copy_reviewed_proposal(root / 'inputs', 'blocked', 'frontend-to-api', root / 'output', root / 'tam.json')

    def test_wrong_target_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.prepare(root)
            with self.assertRaisesRegex(ValueError, 'Wrong target'):
                copy_reviewed_proposal(root / 'inputs', 'blocked', 'outsider-to-api', root / 'output', root / 'tam.json')
