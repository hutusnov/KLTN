import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import yaml

from netpolguard.tam import validate_tam

ROOT = Path(__file__).resolve().parents[1]


class MultiportFixtureTests(unittest.TestCase):
    def test_generated_fixture_matches_declared_six_relation_design(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'fixture'
            command = [sys.executable, str(ROOT / 'scripts/prepare_multiport_fixture.py'),
                       '--namespace', 'npg-remediation-test', '--output', str(out)]
            subprocess.run(command, check=True, capture_output=True, timeout=30)
            tam = yaml.safe_load((out / 'tam.yaml').read_text())
            self.assertFalse(validate_tam(tam))
            self.assertEqual(len(tam['relations']), 6)
            workloads = {w['id']: w for w in tam['workloads']}
            for filename, expected_drift in [('baseline.yaml', set()), ('open.yaml', {'outsider-to-api'})]:
                policy = yaml.safe_load((out / filename).read_text())
                drift = set()
                for relation in tam['relations']:
                    labels = workloads[relation['source']]['matchLabels']
                    allowed = any(
                        any(all(labels.get(k) == v for k, v in peer['podSelector']['matchLabels'].items())
                            for peer in rule['from'])
                        and any(p['port'] == relation['port'] and p.get('protocol', 'TCP') == relation['protocol']
                                for p in rule['ports'])
                        for rule in policy['spec']['ingress'])
                    if allowed != (relation['expected'] == 'allow'):
                        drift.add(relation['id'])
                self.assertEqual(drift, expected_drift)
            app = list(yaml.safe_load_all((out / 'app.yaml').read_text()))
            api = next(d for d in app if d.get('kind') == 'Deployment' and d['metadata']['name'] == 'api')
            containers = api['spec']['template']['spec']['containers']
            self.assertEqual(len(containers), 1)
            self.assertIn('9090', containers[0]['command'][2])
            self.assertIn('8080,9090', containers[0]['readinessProbe']['exec']['command'][2])
            self.assertFalse(json.loads((out / 'fixture-info.json').read_text())['baselineVerified'])
            original = (out / 'tam.yaml').read_bytes()
            second = subprocess.run(command, capture_output=True, timeout=30)
            self.assertNotEqual(second.returncode, 0)
            self.assertEqual((out / 'tam.yaml').read_bytes(), original)
