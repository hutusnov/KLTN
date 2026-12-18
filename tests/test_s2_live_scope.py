from unittest import TestCase

from scripts.s2_live_scope import affected, replay_guard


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

    def test_skipped_has_no_guard(self):
        data = dict(status="not-run", reason="empty-logical-plan")
        self.assertEqual(replay_guard(self.tam, [], [], set(), data), ("noS2Inventory", []))
        with self.assertRaises(ValueError):
            replay_guard(self.tam, [], [], set(), dict(data, liveScope={}))

    def test_guard_provenance_and_retained_miss(self):
        from copy import deepcopy
        from scripts.rq2_synthetic import scenarios
        _, tam, old, new = next(scenarios(True))
        policy = deepcopy(old[-1])
        policy["metadata"]["name"] = "additional"
        policy["spec"]["podSelector"] = {"matchLabels": {"live": "yes"}}
        new.append(policy)
        pods = {w["id"]: [dict(namespace=w["namespace"], labels=dict(w["matchLabels"]))]
                for w in tam["workloads"]}
        chosen = {r["id"] for r in tam["relations"] if r["destination"] == "alpha"}
        skipped = sorted(r["id"] for r in tam["relations"] if r["destination"] == "beta")
        data = dict(status="complete", inventoryStable=True, originalInventory=pods)
        args = tam, old, new, chosen
        self.assertEqual(replay_guard(*args, data), ("replayOnly", []))
        with self.assertRaisesRegex(ValueError, "Missing runtime"):
            replay_guard(*args, data, require_guard=True)
        recorded = dict(data, liveScope=dict(missing=[], fallbackReason=None))
        self.assertEqual(replay_guard(*args, recorded), ("recordedGuard", []))
        pods["beta"][0]["labels"]["live"] = "yes"
        self.assertEqual(replay_guard(*args, data), ("replayOnly", skipped))
        with self.assertRaisesRegex(ValueError, "disagrees"):
            replay_guard(*args, recorded)
        recorded["liveScope"]["missing"] = skipped
        with self.assertRaisesRegex(ValueError, "despite guard failure"):
            replay_guard(*args, recorded)
