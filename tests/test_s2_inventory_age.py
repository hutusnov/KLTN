from copy import deepcopy
import unittest

from scripts.run_label_trial import inputs
from scripts.s2_inventory_age import label_changes, plans


class InventoryAgeTests(unittest.TestCase):
    def test_label_only_change_with_stable_uid(self):
        for split in (False, True):
            f = inputs(split)
            tam = f["tam"]
            old = {w["id"]: [dict(namespace=w["namespace"], uid=w["id"], labels=w["matchLabels"])]
                   for w in tam["workloads"]}
            new = deepcopy(old)
            new["beta"][0]["labels"]["injected"] = "yes"
            self.assertEqual(label_changes(old, new), [("beta", "injected", None, "yes")])
            result = plans(tam, f["before"]["items"], f["after"]["items"], old, new)
            self.assertEqual(result["template"]["selected"], [])
            self.assertEqual(result["open"], result["template"])
            self.assertEqual(result["baseline"]["selected"], sorted(
                r["id"] for r in tam["relations"] if r["destination"] == "beta"))
            with self.assertRaisesRegex(ValueError, "Incomplete inventory"):
                plans(tam, f["before"]["items"], f["after"]["items"], old, {})

    def test_replacement_and_reassignment(self):
        old = {"a": [dict(uid="one", labels={})], "b": [dict(uid="two", labels={})]}
        for new in ({"a": old["b"], "b": old["a"]}, {"a": old["a"], "b": [dict(uid="three", labels={})]}):
            with self.assertRaisesRegex(ValueError, "replacement"):
                label_changes(old, new)
