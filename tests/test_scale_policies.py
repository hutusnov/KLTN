import unittest

from scripts.audit_scale_policies import compare


class PolicyEvidenceTests(unittest.TestCase):
    def test_only_empty_ingress_may_be_omitted(self):
        key = ("lab", "web")
        policy = {"podSelector": {}, "policyTypes": ["Ingress"]}
        expected = {key: {**policy, "ingress": []}}
        self.assertEqual(compare(expected, expected), [])
        self.assertEqual(compare(expected, {key: policy}), ["lab/web"])
        for changed in (
            {},
            {key: {"podSelector": {}}},
            {key: {**policy, "ingress": [{}]}},
            {key: {**policy, "podSelector": {"matchLabels": {"a": "b"}}}},
        ):
            with self.assertRaises(ValueError):
                compare(expected, changed)

    def test_nonempty_rule_cannot_disappear(self):
        key = ("lab", "web")
        base = {"policyTypes": ["Ingress"], "podSelector": {}}
        with self.assertRaises(ValueError):
            compare({key: {**base, "ingress": [{}]}}, {key: base})
