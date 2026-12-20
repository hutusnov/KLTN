import unittest
from scripts.rq1_witness_sensitivity import omit, prepare, classify


class WitnessTests(unittest.TestCase):
    def test_exact_scope(self):
        policy = dict(kind="NetworkPolicy", metadata=dict(name="npg-witness-access", namespace="one"))
        other = dict(policy, metadata=dict(policy["metadata"], namespace="two"))
        dep = dict(policy, kind="Deployment")
        self.assertEqual(omit([policy, dep, other], "one"), [dep, other])
        for items in ([dep, other], [policy, policy]):
            with self.assertRaises(ValueError):
                omit(items, "one")

    def test_baseline_and_direction(self):
        plan = prepare("small")
        for app, denied, opened in (("teastore", "r010", "r015"), ("online-boutique", "r008", "r017")):
            tam = plan["inputs"][app]["tam"]
            ns = tam["workloads"][0]["namespace"]
            self.assertFalse(classify(omit(plan["before"], ns), tam))
            for case in ("missing-app-policy", "target-mismatch"):
                after = plan["cases"][app + "/" + case]["after"]
                self.assertEqual(classify(after, tam), {denied: "under-permission"})
                self.assertEqual(classify(omit(after, ns), tam), {opened: "over-permission"})
