from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch

from scripts.run_paired_experiment import pilot, schedule, safe_to_continue

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / 'benchmarks/applications/online-boutique/generated'


class PairedExperimentTests(unittest.TestCase):
    def test_environment_lock_blocks_execution_and_changes_definition(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            lock = root / 'environment.json'
            expected = {'python': 'different-build', 'platform': 'linux',
                        'packages': {'PyYAML': '6.0.3', 'jsonschema': '4.25.1'}}
            lock.write_text(json.dumps(expected))
            with patch('scripts.run_paired_experiment.Experiment') as experiment:
                with self.assertRaisesRegex(ValueError, 'Runtime differs'):
                    pilot(BUNDLE, root / 'blocked', 'peer-mismatch', execute=True,
                          context='lab', kubeconfig='config', environment_lock=lock)
                experiment.assert_not_called()
                self.assertFalse((root / 'blocked').exists())
            pilot(BUNDLE, root / 'prepared', 'peer-mismatch', environment_lock=lock)
            manifest = json.loads((root / 'prepared/manifest.json').read_text())
            self.assertEqual(manifest['environmentLock'], expected)
            pilot(BUNDLE, root / 'old', 'peer-mismatch')
            old = json.loads((root / 'old/manifest.json').read_text())
            self.assertNotEqual(manifest['definitionSha256'], old['definitionSha256'])

    def test_manifest_fingerprints_imported_package_not_checkout(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            installed = root / 'installed/netpolguard'
            (installed / 'experiments').mkdir(parents=True)
            module = installed / 'experiments/runner.py'
            module.write_text('# installed runtime marker')
            with patch('scripts.run_paired_experiment.experiment_runtime.__file__', str(module)):
                pilot(BUNDLE, root / 'output', 'peer-mismatch', pairs=2)
            manifest = json.loads((root / 'output/manifest.json').read_text())
            self.assertEqual(set(manifest['sourceHashes']), {'experiments/runner.py'})
            self.assertEqual(manifest['sourceOrigin'], 'imported-netpolguard-package')

    def test_pair_selection_preserves_full_schedule_and_does_not_claim_full_pilot(self):
        with tempfile.TemporaryDirectory() as temp, patch('scripts.run_paired_experiment.Experiment') as runtime:
            runtime.return_value.execute.return_value = {'status': 'passed', 'cleanup': {'passed': True},
                'baselineAccepted': True, 'cases': [{'id': 'peer-mismatch',
                'baselineBefore': {'qualified': True}, 'baselineAfter': {'qualified': True},
                'mutation': {'selectedMeasurementComplete': True}}]}
            out = Path(temp) / 'pilot'
            result = pilot(BUNDLE, out, 'peer-mismatch', pairs=6, seed=42, pair_index=2,
                           execute=True, context='test', kubeconfig='unused')
            self.assertEqual(runtime.call_count, 2)
            self.assertEqual(result['status'], 'measured-pair-diagnostic')
            manifest = json.loads((out / 'manifest.json').read_text())
            self.assertEqual(manifest['schedule'], schedule(6, 42))
            self.assertEqual(manifest['executionPairs'], [2])
            self.assertEqual([call.kwargs['strategy'] for call in runtime.call_args_list], schedule(6, 42)[2]['strategies'])

    def test_balanced_repeatable_order_and_separate_warmup(self):
        rows = schedule(6, 42)
        self.assertEqual(rows, schedule(6, 42))
        self.assertTrue(rows[0]['warmup'])
        self.assertEqual(sum(r['strategies'][0] == 'full-matrix' for r in rows[1:]), 3)
        self.assertEqual(sum(r['warmup'] for r in rows), 1)
        for count in (0, 1, 3, True):
            with self.assertRaises(ValueError):
                schedule(count, 42)

    def test_prepare_never_constructs_runtime_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as temp, patch('scripts.run_paired_experiment.Experiment') as runtime:
            out = Path(temp) / 'pilot'
            result = pilot(BUNDLE, out, 'peer-mismatch', pairs=2)
            self.assertFalse(result['runtimeExecuted'])
            self.assertTrue((out / 'manifest.json').is_file())
            runtime.assert_not_called()
            with self.assertRaises(FileExistsError):
                pilot(BUNDLE, out, 'peer-mismatch', pairs=2)

    def test_failed_cleanup_stops_before_second_strategy(self):
        with tempfile.TemporaryDirectory() as temp, patch('scripts.run_paired_experiment.Experiment') as runtime:
            runtime.return_value.execute.return_value = {'status': 'cleanup-failed', 'cleanup': {'passed': False}}
            result = pilot(BUNDLE, Path(temp) / 'pilot', 'peer-mismatch', pairs=2,
                           execute=True, context='test', kubeconfig='unused')
            self.assertEqual(result['status'], 'incomplete')
            self.assertEqual(runtime.call_count, 1)
            self.assertEqual(len(result['runs']), 1)

    def test_incomplete_observation_is_not_usable(self):
        self.assertFalse(safe_to_continue({'status': 'incomplete', 'cleanup': {'passed': True},
            'baselineAccepted': True, 'cases': [{'id': 'c', 'baselineBefore': {'qualified': True},
            'baselineAfter': {'qualified': True}, 'mutation': {'selectedMeasurementComplete': False}}]}, 'c'))


if __name__ == '__main__':
    unittest.main()
