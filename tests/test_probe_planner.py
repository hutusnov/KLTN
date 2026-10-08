from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import unittest

from netpolguard.cli import main
from netpolguard.documents import DocumentInputError
from netpolguard.probe_planner import build_plan
from netpolguard.oam import tam_digest


def tam():
    return {"apiVersion": "netpolguard/v1alpha1", "kind": "TargetAccessMatrix",
            "metadata": {"name": "planner-example", "revision": "1"},
            "workloads": [{"id": w, "namespace": ns, "kind": "Deployment", "name": w,
                           "matchLabels": {"app": w}} for w, ns in
                          (("frontend", "shop"), ("backend", "shop"), ("database", "data"), ("batch", "jobs"))],
            "relations": [
                {"id": "web-api", "source": "frontend", "destination": "backend", "port": 8080, "protocol": "TCP", "expected": "allow"},
                {"id": "api-db", "source": "backend", "destination": "database", "port": 5432, "protocol": "TCP", "expected": "allow"},
                {"id": "db-web", "source": "database", "destination": "frontend", "port": 8080, "protocol": "TCP", "expected": "deny"},
                {"id": "batch-db", "source": "batch", "destination": "database", "port": 5432, "protocol": "TCP", "expected": "deny"}]}


def policy(namespace="shop"):
    return {"apiVersion": "networking.k8s.io/v1", "kind": "NetworkPolicy",
            "metadata": {"name": "backend", "namespace": namespace},
            "spec": {"podSelector": {"matchLabels": {"app": "backend"}}, "policyTypes": ["Ingress"],
                     "ingress": [{"ports": [{"port": 8080, "protocol": "TCP"}]}]}}


def change_plan(before, after, document=None):
    document = tam() if document is None else document
    return build_plan(document, "change-aware", before, after, baseline_tam=document)


class ProbePlannerTests(unittest.TestCase):
    def test_full_matrix_includes_deny_and_udp(self):
        document = tam()
        document["relations"][0]["protocol"] = "UDP"
        result = build_plan(document)
        self.assertEqual(result["summary"]["selectedRelations"], 4)
        self.assertEqual(result["summary"]["plannedRelationReductionPercent"], 0)
        self.assertEqual(result["tamSha256"], tam_digest(document))
        self.assertEqual({r["expected"] for r in result["selectedRelations"]}, {"allow", "deny"})
        self.assertIn("UDP", {r["protocol"] for r in result["selectedRelations"]})

    def test_namespace_selection_includes_both_cross_namespace_directions(self):
        before, after = policy(), policy()
        after["spec"]["ingress"] = []
        result = change_plan([before], [after])
        self.assertEqual({r["relationId"] for r in result["selectedRelations"]}, {"web-api", "api-db", "db-web"})
        self.assertEqual(result["omittedRelationIds"], ["batch-db"])
        self.assertEqual(result["summary"]["plannedRelationReductionPercent"], 25)
        self.assertTrue(all(r["reasons"] for r in result["selectedRelations"]))

    def test_no_changes_means_untested_not_pass(self):
        result = change_plan([policy()], [policy()])
        self.assertEqual(result["selectedRelations"], [])
        self.assertEqual(result["executionStatus"], "not-run")
        self.assertEqual(result["ciVerdict"], "not-evaluated")
        self.assertEqual(len(result["omittedRelationIds"]), 4)

    def test_missing_baseline_selects_all(self):
        result = build_plan(tam(), "change-aware", [], [])
        self.assertEqual(result["fallbackReason"], "baseline-tam-missing")
        self.assertEqual(result["summary"]["selectedRelations"], 4)

    def test_changed_intent_selects_all_despite_unchanged_manifests(self):
        old, new = tam(), tam()
        new["relations"][0]["expected"] = "deny"
        result = build_plan(new, "change-aware", [], [], baseline_tam=old)
        self.assertEqual(result["fallbackReason"], "tam-changed")
        self.assertEqual(result["summary"]["selectedRelations"], 4)

    def test_namespace_and_unknown_resource_change_select_all(self):
        for resource in (
            {"apiVersion": "v1", "kind": "Namespace", "metadata": {"name": "other", "labels": {"team": "x"}}},
            {"apiVersion": "cilium.io/v2", "kind": "CiliumNetworkPolicy", "metadata": {"name": "all"}},
        ):
            result = change_plan([], [resource])
            self.assertEqual(result["summary"]["selectedRelations"], 4)
            self.assertTrue(all(r["reasons"][0]["scope"] == "all" for r in result["selectedRelations"]))

    def test_policy_deletion_and_namespace_move(self):
        self.assertEqual(change_plan([policy()], [])["summary"]["selectedRelations"], 3)
        result = change_plan([policy()], [policy("jobs")])
        self.assertEqual(result["summary"]["selectedRelations"], 4)

    def test_broad_and_expression_selectors_do_not_narrow(self):
        for selector in ({}, {"matchExpressions": [{"key": "app", "operator": "DoesNotExist"}]}):
            new = policy()
            new["spec"]["podSelector"] = selector
            result = change_plan([policy()], [new])
            self.assertEqual(result["summary"]["selectedRelations"], 3)
            nodes = result["graph"]["nodes"]
            self.assertTrue(any(n.get("expression") == selector for n in nodes if n["type"] == "selector"))

    def test_labels_and_service_selector_change_expand_namespace(self):
        for resource in (
            {"apiVersion": "apps/v1", "kind": "Deployment", "metadata": {"name": "backend", "namespace": "shop"},
             "spec": {"template": {"metadata": {"labels": {"app": "changed"}}}}},
            {"apiVersion": "v1", "kind": "Service", "metadata": {"name": "backend", "namespace": "shop"},
             "spec": {"selector": {"app": "backend"}}},
        ):
            result = change_plan([], [resource])
            self.assertEqual(result["summary"]["selectedRelations"], 3)

    def test_graph_integrity_and_peer_selector_provenance(self):
        obj = policy()
        obj["spec"]["ingress"] = [{"from": [{"namespaceSelector": {"matchLabels": {"team": "a"}}, "podSelector": {}}]}]
        result = change_plan([], [obj])
        graph = result["graph"]
        nodes = {n["id"]: n for n in graph["nodes"]}
        self.assertEqual(len(nodes), len(graph["nodes"]))
        for edge in graph["edges"]:
            self.assertIn(edge["source"], nodes)
            self.assertIn(edge["target"], nodes)
        paths = {n["path"] for n in nodes.values() if n["type"] == "selector"}
        self.assertIn("/spec/ingress/0/from/0/namespaceSelector", paths)
        self.assertIn("/spec/ingress/0/from/0/podSelector", paths)

    def test_unrelated_namespace_omits_all_without_success_verdict(self):
        result = change_plan([], [policy("unrelated")])
        self.assertEqual(result["selectedRelations"], [])
        self.assertEqual(result["ciVerdict"], "not-evaluated")

    def test_inputs_unchanged_and_deterministic(self):
        document, before, after = tam(), [policy()], []
        saved = deepcopy([document, before, after])
        result = change_plan(before, after, document)
        self.assertEqual(result, change_plan(before, after, document))
        self.assertEqual([document, before, after], saved)
        result["selectedRelations"][0]["source"]["matchLabels"]["app"] = "mutated"
        self.assertEqual([document, before, after], saved)

    def test_invalid_inputs(self):
        for kwargs in ({"strategy": "bad"}, {"strategy": "change-aware"}, {"before": []},
                       {"baseline_tam": {}}, {"default_namespace": ""}):
            with self.subTest(kwargs=kwargs), self.assertRaises(DocumentInputError):
                build_plan(tam(), **kwargs)
        with self.assertRaises(DocumentInputError):
            build_plan({})

    def test_secret_values_not_exported(self):
        secret = {"apiVersion": "v1", "kind": "Secret", "metadata": {"name": "auth"},
                  "stringData": {"password": "DO_NOT_EXPORT"}}
        result = change_plan([], [secret])
        self.assertNotIn("DO_NOT_EXPORT", json.dumps(result))
        self.assertEqual(result["summary"]["selectedRelations"], 4)

    def test_cli_full_and_invalid_change_aware(self):
        path = str(Path(__file__).resolve().parents[1] / "examples/tam/minimal.yaml")
        for args, expected in ((["plan-probes", "--tam", path], 0),
                               (["plan-probes", "--tam", path, "--strategy", "change-aware"], 2)):
            output = io.StringIO()
            with redirect_stdout(output):
                code = main(args)
            self.assertEqual(code, expected)
            self.assertIsInstance(json.loads(output.getvalue()), dict)


if __name__ == "__main__":
    unittest.main()
