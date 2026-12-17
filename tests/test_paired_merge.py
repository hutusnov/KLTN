import json
import hashlib
from pathlib import Path
import tempfile
import unittest

from scripts.run_paired_experiment import pilot
from scripts.merge_paired_evidence import merge, runtime_environment_review

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / 'benchmarks/applications/teastore/generated'


class MergeTests(unittest.TestCase):
    def test_environment_review_detects_versions_missing_and_tampering(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sources = [(root, {'executionPairs': [1]})]
            self.assertEqual(runtime_environment_review(sources)['status'], 'incomplete')
            env = {'python': '3.12-build-a', 'platform': 'linux', 'packages': {},
                   'runtimeApi': 'runner', 'contract': 'v1alpha1'}
            def write(strategy, value):
                folder = root / 'pair-01' / strategy
                folder.mkdir(parents=True, exist_ok=True)
                raw = json.dumps(value).encode()
                (folder / 'environment.json').write_bytes(raw)
                (folder / 'artifact-hashes.json').write_text(json.dumps(
                    {'environment.json': hashlib.sha256(raw).hexdigest()}))
            for strategy in ('full-matrix', 'change-aware'):
                write(strategy, env)
            report = runtime_environment_review(sources)
            self.assertEqual(report['status'], 'matching-records')
            self.assertFalse(report['equivalenceProven'])
            write('change-aware', dict(env, python='3.12-build-b'))
            self.assertEqual(runtime_environment_review(sources)['status'], 'different-records')
            (root / 'pair-01/change-aware/environment.json').write_text('{}')
            with self.assertRaisesRegex(ValueError, 'checksum'):
                runtime_environment_review(sources)

    def test_distinct_pairs_preserve_sources_and_reject_duplicates(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            inputs = []
            for index in (1, 2):
                folder = root / str(index)
                pilot(BUNDLE, folder, 'peer-mismatch', pairs=2, pair_index=index)
                (folder / ('pair-%02d' % index)).mkdir()
                inputs.append(folder)
            receipt = merge(inputs, root / 'merged')
            self.assertFalse(receipt['environmentEquivalenceVerified'])
            self.assertEqual(json.loads((root / 'merged/manifest.json').read_text())['executionPairs'], [1, 2])
            self.assertTrue((inputs[0] / 'manifest.json').is_file())
            with self.assertRaises(ValueError):
                merge([inputs[0], inputs[0]], root / 'duplicate')
            with self.assertRaises(FileExistsError):
                merge(inputs, root / 'merged')
            path = inputs[1] / 'manifest.json'
            data = json.loads(path.read_text())
            data['attempts'] = 4
            path.write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                merge(inputs, root / 'changed')
