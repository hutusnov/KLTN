import json
from pathlib import Path
import tempfile
import unittest

from scripts.prepare_teastore_remediation import prepare
from netpolguard.experiments.runner import compile_mutant

SOURCE = Path(__file__).resolve().parents[1] / 'benchmarks/applications/teastore/generated'


class TeaStoreRemediationFixtureTests(unittest.TestCase):
    def test_copy_preserves_workloads_and_rebinds_cases_without_observations(self):
        before = {p.name: p.read_bytes() for p in SOURCE.iterdir() if p.is_file()}
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'fixture'
            receipt = prepare(SOURCE, 'npg-remediation-teastore', out)
            read = lambda name: json.loads((out / (name + '.json')).read_text())
            self.assertFalse(receipt['runtimeExecuted'])
            self.assertFalse((out / 'oam.json').exists())
            self.assertFalse((out / 'proposal.json').exists())
            self.assertEqual(read('namespace')['metadata']['labels']['netpolguard.io/purpose'], 'remediation-sandbox')
            original = json.loads(before['app.json'])
            for old, new in zip(original['items'], read('app')['items']):
                self.assertEqual(old['spec'], new['spec'])
                self.assertEqual(new['metadata']['namespace'], receipt['namespace'])
            self.assertEqual(len(read('tam')['relations']), 21)
            for case in read('cases'):
                self.assertEqual(case['review']['decision'], 'pending')
                compile_mutant(read('baseline')['items'], read('tam'), case, receipt['namespace'])
            with self.assertRaises(ValueError):
                prepare(SOURCE, 'npg-remediation-teastore', out)
        self.assertEqual(before, {p.name: p.read_bytes() for p in SOURCE.iterdir() if p.is_file()})

    def test_rejects_non_sandbox_before_writing(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'fixture'
            with self.assertRaises(ValueError):
                prepare(SOURCE, 'production', out)
            self.assertFalse(out.exists())
