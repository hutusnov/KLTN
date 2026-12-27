import unittest

from netpolguard.runtime.policy_scope import policy_gap


def obj(name, ns="a", **spec):
    return dict(metadata=dict(name=name, namespace=ns), spec=spec)


class PolicyScopeTests(unittest.TestCase):
    tam = {"workloads": [{"namespace": "a"}]}

    def test_scope(self):
        seen = [obj("a"), obj("b", ingress=[]), obj("c", ns="other")]
        after = [obj("a", policyTypes=["Egress"]), obj("d")]
        self.assertEqual(policy_gap(self.tam, after, dict(policies=seen)),
                         dict(onlyInCluster=["a/b"], onlyInManifest=["a/d"], changed=["a/a"]))

    def test_api_defaults_and_order(self):
        desired = obj("a", ingress=[dict(ports=[dict(port=80), dict(port=81)])])
        del desired["metadata"]["namespace"]
        actual = obj("a", policyTypes=["Ingress"],
                     ingress=[dict(ports=[dict(port=i, protocol="TCP") for i in (81, 80)])])
        gap = policy_gap(self.tam, [desired], dict(policies=[actual]), "a")
        self.assertFalse(any(gap.values()))
        self.assertNotIn("protocol", desired["spec"]["ingress"][0]["ports"][0])

    def test_uncomparable_rules_are_not_mismatches(self):
        for rules in (None, {}, [None], [{"ports": None}], [{"ports": ["bad"]}]):
            with self.subTest(rules=rules):
                after = [obj("a", ingress=rules), obj("b", policyTypes=["Egress"])]
                result = policy_gap(self.tam, after, dict(policies=[obj("a"), obj("b")]))
                self.assertEqual(result["uncompared"], ["a/a"])
                self.assertEqual(result["changed"], ["a/b"])

    def test_ambiguous_resource_and_missing_spec(self):
        result = policy_gap(self.tam, [obj("a"), obj("a"), {"metadata": {"name": "b"}}],
                            dict(policies=[]), "a")
        self.assertEqual(result["uncompared"], ["a/a", "a/b"])
        self.assertFalse(result["onlyInManifest"])
