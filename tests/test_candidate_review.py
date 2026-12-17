import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('prepare_candidate_review', ROOT / 'scripts/prepare_candidate_review.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class CandidateReviewTests(unittest.TestCase):
    def test_inputs_exclude_candidate_answers_and_forms_are_unanswered(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / 'review'
            module.prepare(ROOT / 'benchmarks/extended-candidates-v2', output)
            for app, count in [('teastore', 21), ('online-boutique', 27)]:
                inputs = output / 'inputs' / app
                self.assertEqual(len(list(inputs.glob('case-*/after.json'))), 9)
                for path in inputs.rglob('*.json'):
                    content = path.read_text()
                    for forbidden in ('affectedRelationIds', 'over-permission', 'under-permission', 'rationale', 'peer-mismatch'):
                        self.assertNotIn(forbidden, content)
                for slot in ('slot-1', 'slot-2'):
                    form = json.loads((output / 'forms' / slot / (app + '.json')).read_text())
                    self.assertIsNone(form['reviewer'])
                    self.assertFalse(form['evaluationEligible'])
                    self.assertEqual(len(form['cases']), 9)
                    for case in form['cases']:
                        self.assertEqual(len(case['independentLabels']), count)
                        self.assertEqual(set(case['independentLabels'].values()), {None})
            hashes = json.loads((output / 'artifact-hashes.json').read_text())
            for name, expected in hashes.items():
                self.assertEqual(hashlib.sha256((output / name).read_bytes()).hexdigest(), expected)
            with self.assertRaises(FileExistsError):
                module.prepare(ROOT / 'benchmarks/extended-candidates-v2', output)
