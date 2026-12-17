from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.run_extended_batch import BATCHES, cohort_schedule, measurement_complete, run_batch


class ExtendedBatchTests(unittest.TestCase):
    def test_preparation_covers_all_cases_and_freezes_both_apps_without_runtime(self):
        self.assertEqual(len(set(sum(BATCHES, ()))), 9)
        with tempfile.TemporaryDirectory() as temp, patch('scripts.run_extended_batch.Experiment') as runtime:
            for app in ('teastore', 'online-boutique'):
                for batch in (1, 2, 3):
                    manifests = []
                    for strategy in ('full-matrix', 'change-aware'):
                        out = Path(temp) / f'{app}-{batch}-{strategy}'
                        result = run_batch(app, strategy, batch, out)
                        self.assertFalse(result['runtimeExecuted'])
                        manifests.append(json.loads((out / 'batch-manifest.json').read_text()))
                        self.assertTrue((out / 'image-lock.json').is_file())
                    self.assertEqual(manifests[0]['bundleHashes'], manifests[1]['bundleHashes'])
                    self.assertEqual(manifests[0]['caseOrder'], manifests[1]['caseOrder'])
                    self.assertEqual(manifests[0]['comparisonDefinitionSha256'], manifests[1]['comparisonDefinitionSha256'])
                    self.assertTrue(manifests[0]['sourceHashes'])
                    self.assertEqual(set(manifests[0]['provenanceHashes']), {'source-lock.json', 'image-lock.json'})
            runtime.assert_not_called()

    def test_schedule_covers_every_app_batch_strategy_once(self):
        rows = cohort_schedule()
        self.assertEqual(len(rows), 12)
        self.assertEqual(len({(r['application'], r['batch'], r['strategy']) for r in rows}), 12)
        self.assertEqual(sum(r['strategy'] == 'full-matrix' for r in rows[::2]), 3)

    def test_complete_measurement_can_disagree_with_candidate_but_needs_cleanup(self):
        cases = BATCHES[0]
        result = {'status': 'incomplete', 'baselineAccepted': True, 'cleanup': {'passed': True},
                  'cases': [{'id': c, 'baselineBefore': {'qualified': True}, 'baselineAfter': {'qualified': True},
                             'mutation': {'selectedMeasurementComplete': True}, 'labelsAgree': False} for c in cases]}
        self.assertTrue(measurement_complete(result, cases))
        for key in ('baselineBefore', 'baselineAfter', 'mutation'):
            broken = deepcopy(result)
            broken['cases'][0][key] = {}
            self.assertFalse(measurement_complete(broken, cases))
        result['cleanup']['passed'] = False
        self.assertFalse(measurement_complete(result, cases))

    def test_execution_refuses_unconfirmed_environment_before_creating_output(self):
        with tempfile.TemporaryDirectory() as temp, patch('scripts.run_extended_batch.Experiment') as runtime:
            out = Path(temp) / 'blocked'
            with self.assertRaises(ValueError):
                run_batch('teastore', 'full-matrix', 1, out, execute=True, context='production', kubeconfig='unused')
            runtime.assert_not_called()
            self.assertFalse(out.exists())
