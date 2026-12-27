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

    def test_empty_rules_omitted_by_api(self):
        empty = deepcopy(self.policy)
        empty['spec']['ingress'] = []
        observed = deepcopy(empty)
        del observed['spec']['ingress']
        self.evidence['policySnapshot']['policies'] = [observed]
        self.assertEqual(modeled_drift(self.tam, self.evidence, empty, self.base), [])
        with self.assertRaises(ValueError):
            self.drift(self.base)

    def test_target_fixed_but_other_alert_remains(self):
        from netpolguard.remediation.snapshot import classify
        result = classify('a', ['a', 'b'], ['b', 'c'])
        self.assertFalse(result['unresolved'])
        self.assertEqual(result['status'], 'rejected')
        self.assertEqual(result['remainingAlerts'], ['b'])
        self.assertEqual(result['resolvedAlerts'], ['a'])
        self.assertEqual(result['newAlerts'], ['c'])

    def test_tea_patch_comparison(self):
        import json
        docs = Path(__file__).resolve().parents[1] / 'docs/experiments'
        screens = json.loads((docs / 'tea-patch-screens.json').read_text())
        delta = json.loads((docs / 'tea-patch-delta.json').read_text())['comparisons']
        self.assertEqual(screens['both']['status'], 'prepared-unverified')
        self.assertEqual(len(delta['both']['lostOutsideTam']), 5)
        for key, missing in [('r008', ['r013']), ('r013', ['r008']), ('both', [])]:
            self.assertEqual(screens[key]['remainingAlerts'], missing)
            self.assertEqual(delta[key]['drift'], missing)
            self.assertFalse(screens[key]['runtimeExecuted'])
            self.assertEqual(screens[key]['newAlerts'], [])
            if missing:
                self.assertEqual(screens[key]['status'], 'rejected')


class LocalBindingTests(unittest.TestCase):
    def test_only_local_metadata_can_extend_candidate(self):
        from unittest.mock import patch
        from netpolguard.remediation.snapshot import check_binding

        original = dict(method="model-import", before={}, after={}, targetRelationId="r1",
                        explanation="repair", oamSha256="original", humanReviewRequired=True)
        info = dict(provider="ollama-local", model="test:1b", digest="a" * 64)
        proposed = dict(original, provenance=info)
        with patch("netpolguard.remediation.snapshot.candidate", side_effect=lambda *a: dict(original)):
            check_binding({}, {}, proposed)
            check_binding({}, {}, original)
            for extra in (None, {}, dict(info, verified=True), dict(info, digest="bad"),
                          dict(info, provider="remote"), dict(info, model=" ")):
                with self.assertRaisesRegex(ValueError, "metadata"):
                    check_binding({}, {}, dict(original, provenance=extra))
            for edit in (dict(oamSha256="changed"), dict(humanReviewRequired=False),
                         dict(after={"extra": True}), dict(verified=True)):
                with self.assertRaisesRegex(ValueError, "binding"):
                    check_binding({}, {}, dict(proposed, **edit))
            original["method"] = "rule-based"
            with self.assertRaisesRegex(ValueError, "metadata"):
                check_binding({}, {}, dict(original, provenance=info))
