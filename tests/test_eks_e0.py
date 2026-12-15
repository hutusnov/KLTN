import csv
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'docs/eks'))
from e0 import inspect_cases, validate_bundle


class EksOffline(unittest.TestCase):
    def setUp(self):
        self.app = 'teastore'
        self.data = validate_bundle(ROOT/'benchmarks/applications/teastore/generated')
        self.rows = list(csv.DictReader((ROOT/'docs/eks/cases.csv').read_text().splitlines()))[:3]

    def check(self):
        return inspect_cases(self.app,self.rows,self.data)

    def test_wrong_relation(self):
        self.rows[0]['affected']='r015'
        with self.assertRaises(ValueError):
            self.check()

    def test_duplicate_case(self):
        self.rows[1]=self.rows[0]
        with self.assertRaises(ValueError):
            self.check()

    def test_extra_drift_on_control(self):
        self.data['cases'][2]['expected']['labels']['r001']='over-permission'
        with self.assertRaises(ValueError):
            self.check()

    def test_reject_relabelled_review(self):
        self.rows[0]['evaluationEligible']='True'
        with self.assertRaises(ValueError):
            self.check()

    def test_replicas_counted(self):
        first=next(o for o in self.data['app']['items'] if o['kind']=='Deployment')
        initial=self.check()
        first['spec']['replicas']=2
        self.assertEqual(self.check()['totalPods'],initial['totalPods']+1)
