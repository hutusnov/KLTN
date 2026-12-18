from unittest import TestCase

from scripts.s2_live_scope import affected


class LiveScopeTests(TestCase):
    def setUp(self):
        self.tam = dict(workloads=[dict(id=w, namespace="one") for w in ("a", "b")],
                        relations=[dict(id="ab", source="a", destination="b"),
                                   dict(id="ba", source="b", destination="a")])
        self.pods = {"a": [dict(namespace="one", labels={})],
                     "b": [dict(namespace="one", labels={}), dict(namespace="one", labels={"live": "yes"})]}

    def policy(self, direction, namespace="one"):
        return dict(metadata=dict(namespace=namespace),
                    spec=dict(podSelector={"matchLabels": {"live": "yes"}}, policyTypes=[direction]))

    def test_one_matching_replica(self):
        self.assertEqual(affected(self.tam, self.pods, [self.policy("Ingress")]), {"ab"})
        self.assertEqual(affected(self.tam, self.pods, [self.policy("Egress")]), {"ba"})
        self.assertEqual(affected(self.tam, self.pods, [self.policy("Ingress", "other")]), set())

    def test_old_and_new_membership(self):
        self.assertEqual(affected(self.tam, self.pods, [self.policy("Ingress"), self.policy("Egress")]),
                         {"ab", "ba"})

    def test_missing_pods(self):
        self.pods["b"] = []
        with self.assertRaises(ValueError):
            affected(self.tam, self.pods, [self.policy("Ingress")])
