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
