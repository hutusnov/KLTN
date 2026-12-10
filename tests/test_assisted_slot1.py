import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('assisted', ROOT / 'scripts/complete_assisted_slot1.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class AssistedSlotTests(unittest.TestCase):
    def test_second_slot_stays_unsigned_and_non_independent(self):
        packet = ROOT / 'results/extended-v2-review-20261210-01'
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / 'slot2'
            module.complete(packet, output, slot='slot-2')
            form = json.loads((output / 'teastore.json').read_text(encoding='utf-8'))
            self.assertEqual(form['reviewSlot'], 'slot-2')
            self.assertIsNone(form['reviewer'])
            self.assertFalse(form['evaluationEligible'])
            self.assertEqual(form['reviewMode'], 'assisted-non-independent-draft')
            with self.assertRaises(ValueError):
                module.complete(packet, Path(temp) / 'invalid', slot='../slot-1')

    def test_complete_answers_do_not_claim_independent_approval(self):
        packet = ROOT / 'results/extended-v2-review-20261210-01'
        before = (packet / 'forms/slot-1/teastore.json').read_bytes()
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / 'draft'
            rows = module.complete(packet, output)
            self.assertEqual(len(rows), 18)
            self.assertTrue(all(r['candidateAgreement'] for r in rows))
            relations = 0
            for app in ('teastore', 'online-boutique'):
                form = json.loads((output / (app + '.json')).read_text(encoding='utf-8'))
                self.assertIsNone(form['reviewer'])
                self.assertIsNone(form['reviewedAt'])
                self.assertEqual(form['decision'], 'pending')
                self.assertFalse(form['evaluationEligible'])
                for case in form['cases']:
                    self.assertNotIn(None, case['independentLabels'].values())
                    relations += len(case['relationChecks'])
            self.assertEqual(relations, 432)
            with self.assertRaises(FileExistsError):
                module.complete(packet, output)
        self.assertEqual(before, (packet / 'forms/slot-1/teastore.json').read_bytes())
