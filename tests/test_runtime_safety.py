import unittest
from unittest.mock import Mock, patch

from netpolguard.runtime.core import Flow, ValidationError
from netpolguard.runtime.safety import assess
from netpolguard.runtime.dedicated import dedicated_probe


class SafetyTests(unittest.TestCase):
    def setUp(self):
        self.tam = {'workloads': [{'id': 'a', 'namespace': 'lab'}, {'id': 'b', 'namespace': 'lab'}]}
        self.inventory = {'a': [{}, {}], 'b': [{}, {}, {}]}
        self.flows = {Flow('a', 'b', 8080, 'TCP'): True}

    def test_replica_product_and_attempts(self):
        result = assess(self.tam, self.inventory, self.flows, 3, ['b'], max_attempts=18)
        self.assertEqual((result['probePods'], result['measurementPairs'], result['measurementAttempts']), (5, 6, 18))
        self.assertTrue(result['accepted'])
        self.assertFalse(assess(self.tam, self.inventory, self.flows, 3, max_attempts=17)['accepted'])

    def test_namespace_scope_is_independent_of_tam(self):
        with self.assertRaisesRegex(ValidationError, 'outside'):
            assess(self.tam, self.inventory, self.flows, 3, allowed_namespaces=['other'])
        for invalid in ([], 'lab', [' lab']):
            with self.assertRaises(ValidationError):
                assess(self.tam, self.inventory, self.flows, 3, allowed_namespaces=invalid)

    def test_invalid_budget(self):
        for invalid in (True, 0, -1, 2.5):
            with self.assertRaises(ValidationError):
                assess(self.tam, self.inventory, self.flows, 3, max_probe_pods=invalid)

    def test_control_cost_can_exceed_budget_with_measurements_under_limit(self):
        result = assess(self.tam, self.inventory, self.flows, 3,
                        controls_enabled=True, max_total_attempts=107)
        self.assertEqual(result['controlAttemptsUpperBound'], 90)
        self.assertEqual(result['totalAttemptsUpperBound'], 108)
        self.assertFalse(result['accepted'])
        self.assertTrue(assess(self.tam, self.inventory, self.flows, 3,
                              controls_enabled=True, max_total_attempts=108)['accepted'])
        self.assertEqual(assess(self.tam, self.inventory, self.flows, 3)['totalAttemptsUpperBound'], 18)

    def test_control_budget_rejected_before_creation(self):
        client = Mock()
        client.control_config = {'sentinel': {'namespace': 'lab'}}
        client.requires_control_source.return_value = False
        evidence = {}
        with patch('netpolguard.runtime.dedicated.plan', return_value=self.flows), \
             patch('netpolguard.runtime.dedicated.workload_inventory', return_value=self.inventory):
            with self.assertRaisesRegex(ValidationError, 'exceeds safety budget'):
                dedicated_probe(self.tam, client, 'lab', max_total_attempts=107, evidence=evidence)
        client.run.assert_not_called()
        self.assertEqual(evidence['safetyBudget']['totalAttemptsUpperBound'], 108)

    def test_budget_rejection_precedes_all_mutations(self):
        client = Mock()
        client.requires_control_source.return_value = False
        evidence = {}
        with patch('netpolguard.runtime.dedicated.plan', return_value=self.flows), \
             patch('netpolguard.runtime.dedicated.workload_inventory', return_value=self.inventory):
            with self.assertRaisesRegex(ValidationError, 'exceeds safety budget'):
                dedicated_probe(self.tam, client, 'lab', max_probe_pods=1, evidence=evidence)
        client.run.assert_not_called()
        self.assertFalse(evidence['safetyBudget']['accepted'])
        self.assertEqual(evidence['cleanup'], [])

    def test_external_sentinel_rejected_before_inventory(self):
        client = Mock()
        client.control_config = {'sentinel': {'namespace': 'outside'}}
        evidence = {}
        with patch('netpolguard.runtime.dedicated.plan', return_value=self.flows), \
             patch('netpolguard.runtime.dedicated.workload_inventory') as inventory:
            with self.assertRaisesRegex(ValidationError, 'Control sentinel namespace'):
                dedicated_probe(self.tam, client, 'lab', allowed_namespaces=['lab'], evidence=evidence)
        inventory.assert_not_called()
        client.run.assert_not_called()
        self.assertEqual(evidence['status'], 'failed')

    def test_external_tam_rejected_before_inventory(self):
        client = Mock()
        client.control_config = None
        with patch('netpolguard.runtime.dedicated.plan', return_value=self.flows), \
             patch('netpolguard.runtime.dedicated.workload_inventory') as inventory:
            with self.assertRaisesRegex(ValidationError, 'TAM namespace'):
                dedicated_probe(self.tam, client, 'lab', allowed_namespaces=['other'])
        inventory.assert_not_called()
        client.run.assert_not_called()
