import unittest
from copy import deepcopy
from scripts.rq1_witness_variant import attach, classify, diagnostics, prepare


class WitnessVariantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = prepare("small")

    def test_other_namespace_and_raw_input_unchanged(self):
        items = self.plan["before"]
        original = deepcopy(items)
        data = self.plan["inputs"]["teastore"]
        names = {o["metadata"]["name"] for o in data["baseline"]["items"]}
        ns = data["tam"]["workloads"][0]["namespace"]
        new = attach(items, ns, names)
        self.assertEqual(items, original)
        self.assertEqual(len(items)-len(new), 1)
        self.assertEqual(sum(o not in items for o in new), len(names))
        for obj in new:
            if obj["metadata"].get("namespace") != ns:
                self.assertIn(obj, original)

    def test_both_directions_and_controls(self):
        data = self.plan["inputs"]["teastore"]
        tam = data["tam"]
        names = {o["metadata"]["name"] for o in data["baseline"]["items"]}
        ns = tam["workloads"][0]["namespace"]
        for case, expected in (("missing-rule", {"r010": "under-permission"}),
                               ("missing-app-policy", {"r015": "over-permission"}),
                               ("equivalent-peer", {})):
            snapshot = self.plan["cases"]["teastore/" + case]["after"]
            new = attach(snapshot, ns, names)
            self.assertEqual(classify(new, tam), expected)
            self.assertFalse(classify(new, diagnostics(tam)))

    def test_reject_unrestricted_helper(self):
        items = deepcopy(self.plan["before"])
        obj = next(o for o in items if o["metadata"]["name"] == "npg-witness-access")
        obj["spec"]["ingress"] = [{}]
        with self.assertRaisesRegex(ValueError, "grant"):
            attach(items, obj["metadata"]["namespace"], set())
