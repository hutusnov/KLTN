from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.run_paired_experiment import pilot, schedule, safe_to_continue

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / 'benchmarks/applications/online-boutique/generated'


class PairedExperimentTests(unittest.TestCase):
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
