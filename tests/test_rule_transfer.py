import unittest
from pathlib import Path
from copy import deepcopy

from netpolguard.documents import load_document
from scripts.rule_transfer import policy_copy
from scripts.s2_rename import alias, shift_port


class TransferTests(unittest.TestCase):
    def setUp(self):
        self.policy = load_document(Path(__file__).resolve().parents[1] / "examples/runtime/baseline.yaml")

    def test_port_only(self):
        before = deepcopy(self.policy)
        result = policy_copy(self.policy, False, True)
        self.assertEqual(before, self.policy)
        self.assertEqual(result["metadata"], before["metadata"])
        self.assertEqual(result["spec"]["ingress"][0]["ports"][0]["port"], shift_port(8080))

    def test_names_only(self):
        result = policy_copy(self.policy, True, False)
        self.assertEqual(result["metadata"]["namespace"], alias("ns", self.policy["metadata"]["namespace"]))
        rule = result["spec"]["ingress"][0]
        self.assertEqual(rule["ports"], self.policy["spec"]["ingress"][0]["ports"])
        self.assertEqual(rule["from"][0]["podSelector"]["matchLabels"],
                         {alias("key", "app"): alias("value", "frontend")})

    def test_cross_namespace_excluded(self):
        self.policy["spec"]["ingress"][0]["from"][0]["namespaceSelector"] = {}
        with self.assertRaisesRegex(ValueError, "Unsupported selector"):
            policy_copy(self.policy, True, True)
