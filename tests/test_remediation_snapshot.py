from copy import deepcopy
from pathlib import Path
import unittest

from netpolguard.documents import load_document
from netpolguard.remediation.snapshot import modeled_drift


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1] / 'examples/runtime'
        self.tam = load_document(root / 'tam.yaml')
        self.policy = load_document(root / 'open.yaml')
        self.base = load_document(root / 'baseline.yaml')
        self.pods = {w['id']: [dict(namespace=w['namespace'], labels=dict(w['matchLabels']))]
                     for w in self.tam['workloads']}
        self.evidence = dict(originalInventory=self.pods, policySnapshot=dict(
            namespaceLabels={'kltn-s2': {}}, policies=[deepcopy(self.policy)]))

    def drift(self, after):
        return modeled_drift(self.tam, self.evidence, self.policy, after)

    def test_control_grant(self):
        self.assertEqual(self.drift(self.policy), ['outsider-to-api'])
        self.assertEqual(self.drift(self.base), [])
        empty = deepcopy(self.policy)
        empty['spec']['ingress'] = []
        self.assertEqual(self.drift(empty), ['control-to-api', 'frontend-to-api'])

    def test_nonuniform_replicas(self):
        other = deepcopy(self.pods['control'][0])
        other['labels']['extra'] = 'yes'
        self.pods['control'].append(other)
        with self.assertRaises(ValueError):
            self.drift(self.base)

    def test_empty_inventory(self):
        self.pods['control'].clear()
        with self.assertRaises(ValueError):
            self.drift(self.base)

    def test_snapshot_mismatch(self):
        self.evidence['policySnapshot']['policies'][0]['spec']['ingress'] = []
        with self.assertRaises(ValueError):
            self.drift(self.base)
