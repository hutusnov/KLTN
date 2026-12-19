import unittest

from scripts.run_ticket_rule import same_inventory
from scripts.ticket_rule_replay import replace, replacement


class TicketRuleTests(unittest.TestCase):
    def test_no_control_patch(self):
        self.assertIsNone(replacement({}, {}, {}))

    def test_scope(self):
        old = dict(metadata={"name": "one"})
        with self.assertRaises(ValueError):
            replace([old, old], old, old)
        with self.assertRaises(ValueError):
            replace([old], old, dict(metadata={"name": "two"}))

    def test_changed_pods(self):
        a = dict(originalInventory=["a"], controlInventory=[], controlConfig={},
                 policySnapshot=dict(namespaceLabels={}))
        self.assertTrue(same_inventory(a, a))
        self.assertFalse(same_inventory(a, dict(a, originalInventory=["b"])))
