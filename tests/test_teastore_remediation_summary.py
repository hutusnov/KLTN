import json
from pathlib import Path
import tempfile
import unittest

from scripts.summarize_teastore_remediation import main, summarize


class SummaryTests(unittest.TestCase):
    def test_reported_pass_without_observations_is_not_complete(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'verification.json').write_text('{"passed": true}')
            result = summarize(root)
            self.assertTrue(result['reportedRunnerPassed'])
            self.assertFalse(result['allFourRuntimeReportsQualified'])
            self.assertIsNone(result['reportedVerifierAccepted'])
            self.assertIsNone(result['phases']['baseline']['summary'])
            self.assertIsNone(result['inventory']['namespacePodCount'])
            self.assertIn('verified/after/report.json', result['missingFiles'])
            self.assertIn('verification.json', result['sourceSha256'])

    def test_replica_count_is_not_observed_pod_count_and_output_is_exclusive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            inventory = {'items': [
                {'kind': 'Deployment', 'metadata': {'name': 'app'},
                 'spec': {'replicas': 3, 'template': {'spec': {'containers': [
                     {'name': 'server', 'image': 'pinned', 'ports': [{'containerPort': 8080}]}]}}},
                 'status': {'readyReplicas': 2}},
                {'kind': 'Pod', 'metadata': {'name': 'pod1'}, 'spec': {}}]}
            (root / 'inventory.txt').write_text(json.dumps(inventory))
            output = root / 'summary.json'
            self.assertEqual(main(['--input', str(root), '--output', str(output)]), 0)
            result = json.loads(output.read_text())
            self.assertEqual(result['inventory']['namespacePodCount'], 1)
            self.assertEqual(result['inventory']['deployments'][0]['desiredReplicas'], 3)
            self.assertEqual(result['inventory']['deployments'][0]['readyReplicas'], 2)
            self.assertFalse(result['inventory']['podCountIsPeak'])
            previous = output.read_bytes()
            with self.assertRaises(FileExistsError):
                main(['--input', str(root), '--output', str(output)])
            self.assertEqual(previous, output.read_bytes())
