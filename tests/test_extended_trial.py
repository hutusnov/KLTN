import unittest
from collections import Counter

from scripts.tea_recommender_trial import CONTROL, inputs, prepare, steps


class ExtendedTrialTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = prepare("extended-small")

    def test_legacy_equivalence(self):
        for catalog, key in [(False, CONTROL), (True, "online-boutique/app-productcatalogservice/missing-rule")]:
            self.assertEqual(inputs(catalog, prepared=self.plan), inputs(case=key, prepared=self.plan))

    def test_schedule(self):
        selected, alerts = set(), Counter()
        self.assertEqual(len(self.plan["cases"]), 48)
        for key in self.plan["cases"]:
            with self.subTest(case=key):
                files = inputs(case=key, prepared=self.plan)
                sequence = list(steps(files))
                self.assertEqual(sequence[-1]["snapshot"], "before")
                app = key.split("/")[0]
                selected.update((app, rid) for rid in files["plan"]["selected"])
                for rid, label in files["static_labels"].items():
                    if label != "match":
                        self.assertIn(rid, files["plan"]["selected"])
                        alerts[label] += 1
        self.assertEqual(len(selected), 44)
        self.assertEqual(alerts, {"under-permission": 28, "over-permission": 16})

    def test_scope(self):
        for catalog, key in [(False, "unknown"), (True, CONTROL)]:
            with self.assertRaisesRegex(ValueError, "ambiguous"):
                inputs(catalog, case=key, prepared=self.plan)
