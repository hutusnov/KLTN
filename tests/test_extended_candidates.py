import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

from netpolguard.experiments.runner import validate_bundle

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('prepare_extended_candidates', ROOT / 'scripts/prepare_extended_candidates.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class ExtendedCandidatesTests(unittest.TestCase):
    def test_two_apps_preserve_inputs_and_keep_review_pending(self):
        for app, affected, outsider in [('teastore', 'r010', 'r015'), ('online-boutique', 'r008', 'r017')]:
            with self.subTest(app=app), tempfile.TemporaryDirectory() as temp:
                source = ROOT / 'benchmarks/applications' / app / 'generated'
                output = Path(temp) / 'new'
                self.assertEqual(module.prepare(source, output), 9)
                for name in ('tam.json', 'app.json', 'baseline.json', 'control-policies.json'):
                    self.assertEqual((source / name).read_bytes(), (output / name).read_bytes())
                cases = {c['id']: c for c in validate_bundle(output)['cases']}
                for name in ('missing-rule', 'missing-app-policy', 'target-mismatch', 'port-mismatch', 'protocol-mismatch'):
                    self.assertEqual(cases[name]['expected']['labels'][affected], 'under-permission')
                self.assertEqual(cases['extra-open-rule']['expected']['labels'][outsider], 'over-permission')
                for case in cases.values():
                    self.assertFalse(case['review']['evaluationEligible'])
                    self.assertEqual(case['review']['decision'], 'pending')
                before = (output / 'cases.json').read_bytes()
                with self.assertRaises(FileExistsError):
                    module.prepare(source, output)
                self.assertEqual(before, (output / 'cases.json').read_bytes())

    def test_reference_check_rejects_inconsistent_candidate_labels(self):
        from unittest.mock import patch
        source = ROOT / 'benchmarks/applications/teastore/generated'
        data = validate_bundle(source)
        data['cases'][0]['expected']['labels']['r010'] = 'match'
        with tempfile.TemporaryDirectory() as temp, patch.object(module, 'validate_bundle', return_value=data):
            output = Path(temp) / 'new'
            with self.assertRaisesRegex(ValueError, 'Candidate labels disagree'):
                module.prepare(source, output)
            self.assertFalse(output.exists())
