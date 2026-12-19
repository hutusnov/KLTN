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
