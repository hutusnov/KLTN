import unittest

from netpolguard.runtime.core import ValidationError
from netpolguard.runtime.dedicated import peer_selector, translate
from netpolguard.runtime.runner import backend_tam
from scripts.synthetic_lab import generate


class NamespaceBarrier(unittest.TestCase):
    def test_explicit_namespace_replaces_implicit_namespace(self):
        ns = {"namespaceSelector": {"matchLabels": {"zone": "front"}}}
        labels = {"k8s:io.cilium.k8s.namespace.labels.zone": "front"}
        self.assertEqual(peer_selector(ns, "back"), {"matchLabels": labels})
        both = dict(ns, podSelector={"matchLabels": {"identity": "client"}})
        self.assertEqual(peer_selector(both, "back"),
                         {"matchLabels": {**labels, "k8s:identity": "client"}})
        self.assertEqual(peer_selector({"podSelector": {}}, "back"),
                         {"matchLabels": {"k8s:io.kubernetes.pod.namespace": "back"}})

    def test_reject_unsupported_peers(self):
        for peer in ({"namespaceSelector": {}}, {"namespaceSelector": {"matchLabels": {}}},
                     {"namespaceSelector": {"matchExpressions": []}},
                     {"namespaceSelector": {"matchLabels": {"zone": "front"}},
                      "podSelector": {"matchLabels": {"io.cilium.k8s.namespace.labels.zone": "other"}}},
                     {"ipBlock": {"cidr": "192.0.2.0/24"}}):
            with self.subTest(peer=peer), self.assertRaises(ValidationError):
                peer_selector(peer, "back")

    def test_synthetic_snapshots(self):
        count = 0
        for split in (False, True):
            for case, files in generate(split):
                for stage in ("opened", "before", "after"):
                    backend_tam(files["open_tam" if stage == "opened" else "tam"])
                    rules = {p["metadata"]["name"]: translate(p) for p in files[stage]["items"]
                             if p["kind"] == "NetworkPolicy"}
                    self.assertIn("sentinel-access", rules)
                    count += 1
                    if case == "peer-namespace" and stage != "opened":
                        prefix = "npg-split-" if split else "npg-single-"
                        ingress = rules[prefix + "one"]["ingress"]
                        labels = [r["fromEndpoints"][0]["matchLabels"] for r in ingress]
                        self.assertIn({"k8s:identity": prefix + "client",
                                       "k8s:io.cilium.k8s.namespace.labels.zone":
                                       "absent" if stage == "after" else prefix + "front"}, labels)
        self.assertEqual(count, 60)

    def test_stale_namespace_even_at_current_revision(self):
        from unittest.mock import Mock, patch
        import json
        from netpolguard.runtime.dedicated import barrier
        peer = {"namespaceSelector": {"matchLabels": {"zone": "old"}}}
        policy = {"metadata": {"uid": "one", "namespace": "back"},
                  "spec": {"podSelector": {}, "ingress": [{"from": [peer]}]}}
        frozen = {"policies": [policy], "namespaceLabels": {"front": {"zone": "new"}}}
        rule = translate(policy)
        rule["labels"] = [{"key": "io.cilium.k8s.policy.uid", "value": "one"},
                          {"key": "io.cilium.k8s.policy.derived-from", "value": "NetworkPolicy"}]
        repo = {"revision": 5, "policy": json.dumps([rule])}
        pod = dict(name="client", namespace="front", uid="u", node="node", ip="10.0.0.1")
        ns = "k8s:io.kubernetes.pod.namespace=front"
        zone = "k8s:io.cilium.k8s.namespace.labels.zone"
        identity = {"id": 2001}
        endpoint = {"id": 1, "status": {"state": "ready", "identity": identity,
                    "external-identifiers": {"pod-name": "front/client"},
                    "networking": {"addressing": [{"ipv4": pod["ip"]}]},
                    "policy": {"realized": {"policy-revision": 5}},
                    "realized": {"options": {"PolicyAuditMode": "Disabled"}}}}
        agent = {"metadata": {"name": "agent", "uid": "a"}, "spec": {"nodeName": "node"}}
        client = Mock()
        client.run.side_effect = lambda args: ({"items": [agent]} if args[0] == "get"
                                               else [endpoint] if "endpoint" in args else repo)
        with patch("netpolguard.runtime.dedicated.snapshot", return_value=frozen):
            for labels in (None, [ns], [ns, zone + "=old"], [zone + "=new"],
                           [ns, zone + "=new", zone + "=old"]):
                identity["labels"] = labels
                with self.assertRaises(ValidationError):
                    barrier(client, frozen, [pod])
            identity["labels"] = [ns, zone + "=new"]
            record = barrier(client, frozen, [pod])[0]["endpoints"][0]
            self.assertEqual(record["namespaceLabels"], {"zone": "new"})
            frozen["namespaceLabels"]["front"] = {}
            with self.assertRaises(ValidationError):
                barrier(client, frozen, [pod])
            identity["labels"] = [ns]
            self.assertEqual(barrier(client, frozen, [pod])[0]["endpoints"][0]["namespaceLabels"],
                             {"zone": None})

    def test_egress_empty_label_and_absent_label_are_distinct(self):
        from netpolguard.runtime.dedicated import namespace_keys, check_namespace_identity
        peer = {"namespaceSelector": {"matchLabels": {"flag": ""}}}
        keys = namespace_keys([{"spec": {"egress": [{"to": [peer]}]}}])
        self.assertEqual(keys, ["flag"])
        labels = ["k8s:io.kubernetes.pod.namespace=back"]
        status = {"identity": {"id": 1234, "labels": labels}}
        frozen = {"namespaceLabels": {"back": {"flag": ""}}}
        with self.assertRaises(ValidationError):
            check_namespace_identity(status, "back", frozen, keys)
        labels.append("k8s:io.cilium.k8s.namespace.labels.flag")
        self.assertEqual(check_namespace_identity(status, "back", frozen, keys), {"flag": ""})
