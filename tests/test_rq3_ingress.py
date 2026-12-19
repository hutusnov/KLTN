import unittest

from scripts.rq3_ingress import grants


def peer(name):
    return {"podSelector": {"matchLabels": {"app": name}}}


def rule(names, port=8080):
    return {"from": [peer(n) for n in names], "ports": [dict(protocol="TCP", port=port)]}


def policy(*rules):
    return dict(metadata=dict(namespace="lab"), spec=dict(**peer("api"), policyTypes=["Ingress"],
                                                        ingress=list(rules)))


class IngressTests(unittest.TestCase):
    def test_grouping(self):
        self.assertEqual(grants(policy(rule(["a", "b"]))), grants(policy(rule(["b"]), rule(["a"]))))

    def test_pairing(self):
        self.assertNotEqual(grants(policy(rule(["a"]), rule(["b"], 9090))),
                            grants(policy(rule(["b"]), rule(["a"], 9090))))

    def test_scope(self):
        a = policy()
        b = policy()
        b["metadata"]["namespace"] = "another"
        self.assertNotEqual(grants(a), grants(b))
        b = policy()
        b["spec"].update(peer("elsewhere"))
        self.assertNotEqual(grants(a), grants(b))

    def test_reject_unsupported(self):
        other = rule(["a"])
        other["from"][0]["namespaceSelector"] = {}
        span = rule(["a"])
        span["ports"][0]["endPort"] = 9090
        for obj in (other, span, rule([]), rule(["a"], "http"), {}):
            with self.assertRaises(ValueError):
                grants(policy(obj))
