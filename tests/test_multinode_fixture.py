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

class EvidenceCountTests(unittest.TestCase):
    def test_counts_require_complete_controls_and_unique_cleanup(self):
        from unittest.mock import patch
        from copy import deepcopy
        from scripts.audit_multinode import attempt_counts
        pods = [{"namespace": "lab", "name": name} for name in ("p1", "p2")]
        sample = {"controlEvidence": {"before": [1, 2, 3], "after": [4, 5]}}
        evidence = dict(status="complete", inventoryStable=True, sourceInventory={"src": pods},
                        cleanup=[dict(p, deleted=True) for p in pods], samples=[sample, sample])
        oam = {"attempts": [1, 2]}
        with self.assertRaisesRegex(ValueError, "Invalid control"):
            attempt_counts(evidence, oam)
        with patch("scripts.audit_multinode.qualified", return_value=(True, True)):
            self.assertEqual(attempt_counts(evidence, oam), {"mainAttempts": 2, "controlAttempts": 10})
            for field, value in (("inventoryStable", False), ("status", "failed"),
                                 ("cleanup", evidence["cleanup"][:1] * 2), ("samples", [sample] * 3)):
                with self.subTest(field=field), self.assertRaises(ValueError):
                    attempt_counts({**evidence, field: value}, oam)
            bad = deepcopy(evidence)
            bad["samples"][0]["controlEvidence"]["after"].pop()
            with self.assertRaisesRegex(ValueError, "control count"):
                attempt_counts(bad, oam)
