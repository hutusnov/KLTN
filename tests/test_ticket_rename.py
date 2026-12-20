import unittest
from unittest.mock import patch

from scripts.ticket_rename import inputs, verify, inventory_alias, plan_relations


class IdentityTests(unittest.TestCase):
    def setUp(self):
        f = inputs("price-wide")
        self.args = (f["tam"], f["before"]["items"], f["after"]["items"])
        self.inventory = {w["id"]: [dict(namespace=w["namespace"], labels=w["matchLabels"])]
                          for w in f["tam"]["workloads"]}

    def test_wide_survives_renaming(self):
        self.assertNotIn("ts-basic-service", str(inventory_alias(self.inventory)))
        result = verify(*self.args, self.inventory)
        self.assertEqual(result["selected"], ["r003", "r014", "r133", "r191"])
        self.assertEqual(set(result["drift"]), {"r003", "r014"})

    def test_fallback_is_not_evidence_of_invariance(self):
        self.inventory.pop("ts-basic-service")
        with self.assertRaisesRegex(ValueError, "fallback"):
            verify(*self.args, self.inventory)

    def test_detects_name_sensitive_selection(self):
        def sensitive(tam, *args, **kwargs):
            result = plan_relations(tam, *args, **kwargs)
            if tam["metadata"]["name"] != "ticket-fares":
                result["selected"] = []
            return result
        with patch("scripts.ticket_rename.plan_relations", side_effect=sensitive):
            with self.assertRaisesRegex(ValueError, "Renaming"):
                verify(*self.args, self.inventory)
