from copy import deepcopy
import json
import socket
import subprocess
import sys
import threading
import unittest
from unittest.mock import patch

from netpolguard.runtime.core import ValidationError
from netpolguard.runtime.dedicated import barrier, dedicated_probe, imported_matches, pod_manifest, probe_record, translate, wait_for
from netpolguard.runtime.probe import DATAGRAM_SCRIPT, matches_policy_drop


class DedicatedTests(unittest.TestCase):
    def setUp(self):
        self.policy = {"metadata": {"uid": "policy-1", "namespace": "demo"}, "spec": {
            "podSelector": {"matchLabels": {"app": "api"}}, "policyTypes": ["Ingress"],
            "ingress": [{"from": [{"podSelector": {"matchLabels": {"app": "frontend"}}}],
                         "ports": [{"port": 8080, "protocol": "TCP"}]}]}}

    def test_probe_cpu_configuration_preserves_other_isolation_settings(self):
        source = {"name": "original", "namespace": "demo", "uid": "u", "node": "node", "labels": {"app": "front"}}
        raw = {"spec": {"serviceAccountName": "front"}}
        default = pod_manifest(source, raw, "run", "probe")
        configured = pod_manifest(source, raw, "run", "probe", cpu_limit="1000m")
        self.assertEqual(default["spec"]["containers"][0]["resources"]["limits"]["cpu"], "100m")
        configured["spec"]["containers"][0]["resources"]["limits"]["cpu"] = "100m"
        self.assertEqual(configured, default)
        client = unittest.mock.Mock()
        with self.assertRaisesRegex(ValidationError, "CPU limit"):
            dedicated_probe({}, client, "lab", probe_cpu_limit="unlimited")
        client.run.assert_not_called()

    def repository(self, policy):
        rule = translate(policy)
        rule["labels"] = [{"key": "io.cilium.k8s.policy.uid", "value": "policy-1"},
                          {"key": "io.cilium.k8s.policy.derived-from", "value": "NetworkPolicy"}]
        return {"policy": json.dumps([rule]), "revision": 5}

    def test_updated_policy_with_same_uid_must_be_imported(self):
        old = self.repository(self.policy)
        imported_matches(old, [self.policy])
        changed = deepcopy(self.policy)
        changed["spec"]["ingress"][0]["ports"][0]["port"] = 9090
        with self.assertRaisesRegex(ValidationError, "contents differ"):
            imported_matches(old, [changed])

    def test_deleted_policy_cannot_remain_in_agent(self):
        with self.assertRaises(ValidationError):
            imported_matches(self.repository(self.policy), [])

    def test_unrestricted_peer_uses_cilium_empty_selector(self):
        del self.policy["spec"]["ingress"][0]["from"]
        self.assertEqual(translate(self.policy)["ingress"][0]["fromEndpoints"], [{}])

    def test_unsupported_policy_fails_closed(self):
        self.policy["spec"]["ingress"][0]["from"] = [{"ipBlock": {"cidr": "10.0.0.0/8"}}]
        with self.assertRaisesRegex(ValidationError, "no IP blocks"):
            translate(self.policy)

    def test_readiness_retries_and_records_failures(self):
        log = []
        with patch("netpolguard.runtime.dedicated.time.sleep") as sleep:
            check = unittest.mock.Mock(side_effect=[ValidationError("not Ready"), {"ok": True}])
            self.assertEqual(wait_for(check, 10, 1, log, "ready"), {"ok": True})
            sleep.assert_called_once()
        self.assertEqual([x["ready"] for x in log], [False, True])

    def test_readiness_timeout_never_returns_success(self):
        with patch("netpolguard.runtime.dedicated.time.monotonic", side_effect=[0, 10]):
            with self.assertRaisesRegex(ValidationError, "timed out"):
                wait_for(unittest.mock.Mock(side_effect=ValidationError("not Ready")), 1, 1, [], "ready")

    def test_probe_preserves_labels_without_becoming_service_backend(self):
        source = {"name": "original", "namespace": "demo", "uid": "u", "node": "node", "labels": {"app": "front"}}
        manifest = pod_manifest(source, {"spec": {"serviceAccountName": "front"}}, "run", "probe")
        self.assertEqual(manifest["metadata"]["labels"], source["labels"])
        self.assertTrue(manifest["metadata"]["ownerReferences"][0]["controller"])
        self.assertFalse(manifest["spec"]["automountServiceAccountToken"])
        self.assertTrue(manifest["spec"]["readinessGates"])
        manifest["metadata"]["uid"] = "probe-uid"
        manifest["status"] = {"phase": "Running", "podIP": "10.0.0.1", "containerStatuses": [{"ready": True}],
                              "conditions": [{"type": "Ready", "status": "False"}]}
        self.assertEqual(probe_record(manifest)["uid"], "probe-uid")
        manifest["status"]["conditions"][0]["status"] = "True"
        with self.assertRaisesRegex(ValidationError, "Service backend"):
            probe_record(manifest)

    def test_endpoint_must_realize_imported_revision(self):
        frozen = {"policies": [self.policy]}
        pod = {"name": "api", "namespace": "demo", "uid": "u", "node": "node", "ip": "10.0.0.1"}
        endpoint = {"id": 1, "status": {"state": "ready", "external-identifiers": {"pod-name": "demo/api"},
                     "networking": {"addressing": [{"ipv4": "10.0.0.1"}]},
                     "policy": {"realized": {"policy-revision": 4}},
                     "realized": {"options": {"PolicyAuditMode": "Disabled"}}}}
        client = unittest.mock.Mock()
        def run(args):
            if args[0] == "get":
                return {"items": [{"metadata": {"name": "agent", "uid": "a"}, "spec": {"nodeName": "node"}}]}
            return [endpoint] if "endpoint" in args else self.repository(self.policy)
        client.run.side_effect = run
        with patch("netpolguard.runtime.dedicated.snapshot", return_value=frozen):
            with self.assertRaisesRegex(ValidationError, "not realized"):
                barrier(client, frozen, [pod])
            endpoint["status"]["policy"]["realized"]["policy-revision"] = 5
            self.assertEqual(barrier(client, frozen, [pod])[0]["repositoryRevision"], 5)

    def test_udp_requires_actual_echo_response(self):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as listener:
            listener.bind(("127.0.0.1", 0))
            listener.settimeout(5)
            def echo():
                data, peer = listener.recvfrom(4096)
                listener.sendto(data, peer)
            thread = threading.Thread(target=echo)
            thread.start()
            result = subprocess.run([sys.executable, "-c", DATAGRAM_SCRIPT, "127.0.0.1", str(listener.getsockname()[1]), "1", "UDP"],
                                    capture_output=True, text=True, timeout=5)
            thread.join(5)
            self.assertEqual(json.loads(result.stdout)["resultCode"], 0)
            # No reader/echo remains; UDP send itself must not count as success.
            result = subprocess.run([sys.executable, "-c", DATAGRAM_SCRIPT, "127.0.0.1", str(listener.getsockname()[1]), ".1", "UDP"],
                                    capture_output=True, text=True, timeout=5)
            self.assertEqual(json.loads(result.stdout)["resultCode"], 2)

    def test_failure_after_creation_cleans_only_owned_probe(self):
        source = {"name": "original", "namespace": "demo", "uid": "u", "node": "node", "ip": "10.0.0.1",
                  "labels": {"app": "front"}, "containers": ["app"]}
        tam = {"apiVersion": "netpolguard/v1alpha1", "kind": "TargetAccessMatrix", "workloads": [
            {"id": "front", "namespace": "demo", "podSelector": {"app": "front"}, "endpoints": [{"port": 80, "protocol": "TCP"}]}], "allow": []}
        evidence, created = {}, {}
        client = unittest.mock.Mock()
        def run(args, **kwargs):
            if args[0] == "create":
                from pathlib import Path
                created.update(json.loads(Path(args[2]).read_text()))
                return created
            if args[:2] == ["get", "services"]:
                return {"items": []}
            if args[:2] == ["get", "pods"]:
                return {"items": [created]}
            if args[:2] == ["get", "pod"]:
                return {"metadata": {"uid": "u"}, "spec": {"containers": [{"name": "app"}]}}
            return "deleted"
        client.run.side_effect = run
        def waiting(check, seconds, interval, log, stage):
            if stage == "workload-readiness":
                return {"front": [source]}
            raise ValidationError("injected readiness failure")
        with patch("netpolguard.runtime.dedicated.probe") as socket_probe, \
             patch("netpolguard.runtime.dedicated.wait_for", side_effect=waiting), \
             patch("netpolguard.runtime.dedicated.snapshot", return_value={"policies": []}):
            with self.assertRaisesRegex(ValidationError, "injected"):
                dedicated_probe(tam, client, "test", evidence=evidence)
            socket_probe.assert_not_called()
        self.assertTrue(evidence["cleanup"][0]["deleted"])
        deletes = [c for c in client.run.call_args_list if c.args[0][0] == "delete"]
        self.assertEqual(len(deletes), 1)
        self.assertEqual(deletes[0].args[0][2], created["metadata"]["name"])
        self.assertTrue(deletes[0].kwargs["raw"])

    def test_udp_drop_matches_protocol_and_socket(self):
        source = {"name": "front", "namespace": "demo", "ip": "10.0.0.1"}
        dest = {"name": "api", "namespace": "demo", "ip": "10.0.0.2"}
        sample = {"sourcePort": 30000, "protocol": "UDP", "startedAt": "2026-09-23T00:00:00+00:00", "endedAt": "2026-09-23T00:00:02+00:00"}
        event = {"flow": {"time": "2026-09-23T00:00:01Z", "verdict": "DROPPED", "drop_reason_desc": "POLICY_DENIED",
                          "IP": {"source": source["ip"], "destination": dest["ip"]},
                          "source": {"namespace": "demo", "pod_name": "front"},
                          "destination": {"namespace": "demo", "pod_name": "api"},
                          "l4": {"UDP": {"source_port": 30000, "destination_port": 9999}}}}
        self.assertTrue(matches_policy_drop(event, source, dest, 9999, sample))
        sample["protocol"] = "TCP"
        self.assertFalse(matches_policy_drop(event, source, dest, 9999, sample))

    def test_unready_publishing_service_rejected_before_creation(self):
        source = {"name": "original", "namespace": "demo", "uid": "u", "node": "node", "ip": "10.0.0.1",
                  "labels": {"app": "front"}, "containers": ["app"]}
        tam = {"apiVersion": "netpolguard/v1alpha1", "kind": "TargetAccessMatrix", "workloads": [
            {"id": "front", "namespace": "demo", "podSelector": {"app": "front"}, "endpoints": [{"port": 80, "protocol": "TCP"}]}], "allow": []}
        client = unittest.mock.Mock()
        client.run.return_value = {"items": [{"metadata": {"namespace": "demo"},
            "spec": {"selector": {"app": "front"}, "publishNotReadyAddresses": True}}]}
        with patch("netpolguard.runtime.dedicated.wait_for", return_value={"front": [source]}), \
             patch("netpolguard.runtime.dedicated.snapshot", return_value={"policies": []}):
            with self.assertRaisesRegex(ValidationError, "publishes unready"):
                dedicated_probe(tam, client, "test")
        self.assertFalse(any(call.args[0][0] == "create" for call in client.run.call_args_list))
