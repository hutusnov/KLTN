import unittest
from unittest.mock import patch

from netpolguard.remediation.core import model_request, propose_group


class GroupTests(unittest.TestCase):
    def setUp(self):
        self.tam = dict(workloads=[dict(id=k, namespace="lab", matchLabels=dict(app=k))
                                   for k in ("api", "web", "job", "other")], relations=[])
        self.rows = []
        for source, port in (("web", 80), ("job", 443)):
            relation = dict(source=source, destination="api", port=port, protocol="TCP", expected="allow")
            self.tam["relations"].append(dict(relation, id=source))
            self.rows.append(dict(relation, relationId=source, classification="under-permission"))
        self.policy = dict(apiVersion="networking.k8s.io/v1", kind="NetworkPolicy",
                           metadata=dict(namespace="lab", name="access"),
                           spec=dict(podSelector=dict(matchLabels=dict(app="api")),
                                     policyTypes=["Ingress"], ingress=[]))
        self.args = (self.tam, {}, self.policy, "web")
        mock = patch("netpolguard.remediation.core.context",
                     return_value=(dict(relations=self.rows), self.policy, self.rows[0]))
        mock.start()
        self.addCleanup(mock.stop)

    def test_explicit_opt_in_and_no_cartesian_product(self):
        self.assertNotIn("observedDrift", model_request(*self.args))
        req = model_request(*self.args, group_missing=True)
        self.assertEqual([a["relationId"] for a in req["observedDrift"]], ["job", "web"])
        patch = propose_group(*self.args)
        grants = patch["after"]["spec"]["ingress"]
        self.assertEqual([(r["from"][0]["podSelector"]["matchLabels"]["app"],
                           r["ports"][0]["port"]) for r in grants], [("job", 443), ("web", 80)])
        self.assertTrue(patch["humanReviewRequired"])
        self.assertEqual(self.policy["spec"]["ingress"], [])

    def test_mixed_alerts(self):
        for key, new in (("destination", "other"), ("classification", "over-permission"),
                         ("classification", "untested")):
            with patch.dict(self.rows[1], {key: new}), self.assertRaisesRegex(ValueError, "only missing"):
                propose_group(*self.args)
        self.tam["workloads"][2]["namespace"] = "elsewhere"
        with self.assertRaisesRegex(ValueError, "same-namespace"):
            propose_group(*self.args)

    def test_overlapping_deny(self):
        self.tam["workloads"][-1]["matchLabels"] = dict(app="web", role="other")
        self.tam["relations"].append(dict(id="deny", source="other", destination="api",
                                          protocol="TCP", port=80, expected="deny"))
        with self.assertRaisesRegex(ValueError, "overlaps"):
            propose_group(*self.args)
