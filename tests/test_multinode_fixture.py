import json
from pathlib import Path
import tempfile
import unittest
import yaml
from scripts.prepare_multinode_fixture import prepare
from netpolguard.tam import validate_tam


class MultinodeFixtureTests(unittest.TestCase):
    def test_distinct_placements_preserve_intent_and_replica_counts(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'fixture'
            manifest = prepare(out, 'lab-worker', 'lab-worker2')
            for name, entry in manifest.items():
                folder = out / name
                tam = yaml.safe_load((folder / 'tam.yaml').read_text())
                self.assertFalse(validate_tam(tam))
                self.assertEqual(len(tam['relations']), 3)
                deployments = []
                for file in ('app.yaml', 'controls-app.yaml'):
                    deployments += [d for d in yaml.safe_load_all((folder / file).read_text()) if d.get('kind') == 'Deployment']
                self.assertEqual(len(deployments), 5)
                for d in deployments:
                    self.assertEqual(d['spec']['replicas'], 1)
                    self.assertEqual(d['spec']['template']['spec']['nodeSelector']['kubernetes.io/hostname'], entry['expectedNodes'][d['metadata']['name']])
                self.assertEqual(entry['expectedNodes']['frontend'] == entry['expectedNodes']['api'], name == 'same-node')
                self.assertFalse(entry['runtimeExecuted'])
            with self.assertRaises(FileExistsError):
                prepare(out, 'lab-worker', 'lab-worker2')

    def test_rejects_identical_workers_before_creating_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'fixture'
            with self.assertRaises(ValueError):
                prepare(out, 'worker', 'worker')
            self.assertFalse(out.exists())

    def test_restores_after_interrupted_measurement(self):
        from scripts.run_multinode import execute_layout
        from unittest.mock import Mock, patch
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)
            plan = prepare(dest / "inputs", "worker-a", "worker-b")["same-node"]
            calls = []
            def call(cmd, log, accepted=(0,)):
                calls.append(log.name)
                if log.name == "blocked-probe.json":
                    raise RuntimeError("interrupted")
                return Mock(returncode=0)
            with patch("scripts.run_multinode.stage", return_value=({"observed": {}, "agrees": True}, None)):
                with self.assertRaisesRegex(RuntimeError, "interrupted"):
                    execute_layout(dest, dest / "inputs/same-node", "same-node", plan, [], call)
            self.assertEqual(calls, ["baseline-probe.json", "blocked-apply.json", "blocked-probe.json",
                                     "restored-blocked-apply.json", "restored-blocked-probe.json"])
