import unittest
from copy import deepcopy
from scripts.ledger_retrieve import retrieve
from scripts.ledger_focus import focus


class ContextTest(unittest.TestCase):
    def test_target_integrity(self):
        target = dict(source="x",destination="y",port=80,protocol="TCP",expected="deny")
        data = dict(tam=dict(relations=[dict(target,id="z")]),target=dict(target,relationId="z"))
        before = deepcopy(data)
        self.assertEqual(focus(data)["targetRequirement"],data["tam"]["relations"][0])
        self.assertEqual(data,before)
        data["target"]["expected"]="allow"
        with self.assertRaises(ValueError):
            focus(data)

    def test_retrieval_depends_on_structure(self):
        fields = {"from":[{},{}],"ports":[{},{}]}
        obj = dict(spec=dict(ingress=[fields]))
        first = retrieve(obj)
        self.assertEqual(set(first),{"NetworkPolicyIngressRule.from","NetworkPolicyIngressRule.ports"})
        obj["metadata"] = {"name":"unrelated"}
        self.assertEqual(retrieve(obj),first)
        fields["ports"].pop()
        self.assertIn("NetworkPolicySpec.ingress",retrieve(obj))
