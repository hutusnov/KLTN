import json, unittest
from docs.eks.run_120 import imported_matches, expected_rule
from netpolguard.runtime.core import ValidationError

class EksRules(unittest.TestCase):
    policy = dict(metadata=dict(namespace="lab", name="test", uid="id"),
                  spec=dict(policyTypes=["Ingress"], podSelector=dict(matchLabels=dict(app="web")),
                            ingress=[{"from":[{"podSelector":{"matchLabels":{"app":"client"}}}],
                                      "ports":[{"port":80,"protocol":"TCP"}]}]))

    def test_differences(self):
        rule = expected_rule(self.policy)
        def compare(rows):
            imported_matches({"policy":json.dumps(rows)}, [self.policy])
        compare([rule])
        for key in rule:
            with self.subTest(field=key), self.assertRaises(ValidationError):
                compare([{k:v for k,v in rule.items() if k!=key}])
        for rows in ([],[rule,rule],[dict(rule,L4=None)],[dict(rule,Ingress=False)],
                     [dict(rule,DefaultDeny=False)],[dict(rule,Verdict=1)],
                     [dict(rule,L3=[{}])],[dict(rule,Labels=[])],[dict(rule,Node=0)]):
            with self.assertRaises(ValidationError):
                compare(rows)

    def test_reject_unsupported(self):
        for change in (dict(ingress=[]),dict(policyTypes=["Egress"]),dict(egress=[{}],policyTypes=["Ingress","Egress"])):
            with self.assertRaises(ValidationError):
                expected_rule(dict(self.policy,spec=dict(self.policy["spec"],**change)))

    def test_endpoint_identity(self):
        from docs.eks.run_120 import attach_names
        pod=dict(namespace="lab",name="src",uid="a",ip="10.1.1.3")
        status=dict(id=123,state="ready",identity=dict(id=4),
                    networking=dict(addressing=[dict(ipv4=pod["ip"])]))
        cep=dict(metadata=dict(namespace="lab",name="src",
                               ownerReferences=[dict(kind="Pod",uid="a",name="src")]), status=status)
        ep=dict(id=123,status={**status,"external-identifiers":{}})
        actual=attach_names([ep],[cep],[pod])
        self.assertEqual(actual[0]["status"]["external-identifiers"]["pod-name"],"lab/src")
        self.assertEqual(ep["status"]["external-identifiers"],{})
        for changed in (dict(pod,uid="b"),dict(pod,ip="10.1.1.4"),dict(pod,name="other")):
            with self.assertRaises(ValidationError):
                attach_names([ep],[cep],[changed])
        for rows in ([],[cep,cep],[dict(cep,status=dict(status,identity=dict(id=5)))]):
            with self.assertRaises(ValidationError):
                attach_names([ep],rows,[pod])

    def test_duplicate_peers_are_distinct_rules(self):
        from copy import deepcopy
        policy = deepcopy(self.policy)
        peers = policy["spec"]["ingress"][0]["from"]
        peers.append(deepcopy(peers[0]))
        single = expected_rule(self.policy)
        imported_matches({"policy": json.dumps([single, single])}, [policy])
        for rules in ([single], [expected_rule(policy)], [single, dict(single, L3=[{}])]):
            with self.assertRaises(ValidationError):
                imported_matches({"policy": json.dumps(rules)}, [policy])
