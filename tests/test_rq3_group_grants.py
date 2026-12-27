import unittest
from copy import deepcopy

from scripts.rq3_group_grants import compare


class GroupGrantTest(unittest.TestCase):
    def setUp(self):
        before = dict(apiVersion="networking.k8s.io/v1", kind="NetworkPolicy",
                      metadata=dict(name="target", namespace="test"),
                      spec=dict(policyTypes=["Ingress"], podSelector=dict(matchLabels=dict(app="a")),
                                ingress=[]))
        self.a = dict(before=before, after=deepcopy(before))
        peers = [dict(podSelector=dict(matchLabels=dict(app="a", run=r))) for r in ("x", "y")]
        self.a["after"]["spec"]["ingress"] = [{"from": peers, "ports": [dict(port=80)]}]
        self.b = deepcopy(self.a)
        self.b["after"]["spec"]["ingress"] = [
            {"from": [deepcopy(peer)], "ports": [dict(port=80, protocol="TCP")]}
            for peer in reversed(peers)]

    def test_grouping_and_default_tcp(self):
        result = compare(self.a, self.b)
        self.assertTrue(result["sameTuples"])
        self.assertFalse(result["sameDocument"])

    def test_cross_product_and_selector(self):
        rule = self.b["after"]["spec"]["ingress"][0]
        rule["ports"].append(dict(port=81))
        self.assertFalse(compare(self.a, self.b)["sameTuples"])
        rule["ports"].pop()
        del rule["from"][0]["podSelector"]["matchLabels"]["run"]
        self.assertFalse(compare(self.a, self.b)["sameTuples"])

    def test_cannot_compare_different_starting_policy(self):
        self.b["before"]["metadata"]["namespace"] = "other"
        with self.assertRaises(ValueError):
            compare(self.a, self.b)
