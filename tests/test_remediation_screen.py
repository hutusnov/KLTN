from copy import deepcopy
from pathlib import Path
import unittest

from netpolguard.documents import load_document
from netpolguard.remediation.screen import lost_declared_grants, unwanted_declared_grants

ROOT = Path(__file__).resolve().parents[1]


class PreservationScreenTests(unittest.TestCase):
    def setUp(self):
        self.tam = load_document(ROOT / 'examples/runtime/tam.yaml')
        self.base = load_document(ROOT / 'examples/runtime/baseline.yaml')
        self.open = load_document(ROOT / 'examples/runtime/open.yaml')
        self.blocked = load_document(ROOT / 'examples/runtime/blocked.yaml')

    def test_removing_control_to_fix_frontend_is_flagged(self):
        after = deepcopy(self.base)
        after['spec']['ingress'][0]['from'] = [{'podSelector': {'matchLabels': {'app': 'frontend'}}}]
        self.assertEqual(lost_declared_grants(self.tam, self.blocked, after), ['control-to-api'])

    def test_deny_all_to_fix_outsider_is_flagged(self):
        after = deepcopy(self.open)
        after['spec']['ingress'] = []
        self.assertEqual(lost_declared_grants(self.tam, self.open, after), ['control-to-api', 'frontend-to-api'])

    def test_bounded_rule_repairs_preserve_declared_allow(self):
        self.assertEqual(lost_declared_grants(self.tam, self.blocked, self.base), [])
        self.assertEqual(lost_declared_grants(self.tam, self.open, self.base), [])

    def test_rule_order_does_not_matter(self):
        after = deepcopy(self.base)
        after['spec']['ingress'].reverse()
        self.assertEqual(lost_declared_grants(self.tam, self.base, after), [])

    def test_adding_a_deny_source_as_an_allow_peer_is_flagged(self):
        self.assertEqual(unwanted_declared_grants(self.tam, self.open), ['outsider-to-api'])
        self.assertEqual(unwanted_declared_grants(self.tam, self.base), [])

    def test_missing_allow_and_deny_are_unmeasured(self):
        from netpolguard.remediation.screen import review_scope
        measured = deepcopy(self.tam)
        measured['relations'] = measured['relations'][:1]
        result = review_scope(measured, self.tam, self.base)
        self.assertTrue(result['additionalReviewRequired'])
        self.assertFalse(result['runtimeExecuted'])
        self.assertEqual({r['relationId']: r['grantedByCandidateOnDeclaredLabels']
                          for r in result['unmeasuredAtSelectedDestinations']},
                         {'outsider-to-api': False, 'control-to-api': True})
        self.assertFalse(review_scope(self.tam, self.tam, self.base)['additionalReviewRequired'])

    def test_changed_intent_or_source_is_not_a_superset(self):
        from netpolguard.remediation.screen import review_scope
        for field, key, value in [('relations', 'expected', 'deny'), ('workloads', 'namespace', 'other')]:
            changed = deepcopy(self.tam)
            changed[field][0][key] = value
            with self.assertRaises(ValueError):
                review_scope(self.tam, changed, self.base)

    def test_unrelated_destination_excluded(self):
        from netpolguard.remediation.screen import review_scope
        expanded = deepcopy(self.tam)
        expanded['relations'].append(dict(expanded['relations'][0], id='other', destination='control'))
        self.assertFalse(review_scope(self.tam, expanded, self.base)['additionalReviewRequired'])
