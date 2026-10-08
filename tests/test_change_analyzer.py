from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import tempfile
import unittest

from netpolguard.change_analyzer import analyze_changes, load_snapshot
from netpolguard.cli import main
from netpolguard.documents import DocumentInputError


def policy():
    return {"apiVersion": "networking.k8s.io/v1", "kind": "NetworkPolicy",
            "metadata": {"name": "backend", "namespace": "shop"},
            "spec": {"podSelector": {"matchLabels": {"app": "backend"}},
                     "policyTypes": ["Ingress"], "ingress": [{"ports": [{"port": 8080, "protocol": "TCP"}]}]}}


class ChangeAnalyzerTests(unittest.TestCase):
    def test_port_change_preserves_context_without_mutation(self):
        old = policy()
        new = deepcopy(old)
        new["spec"]["ingress"][0]["ports"][0]["port"] = 8081
        saved = deepcopy([old, new])
        result = analyze_changes([old], [new])
        self.assertEqual(result["impact"], {"mode": "namespace", "namespaces": ["shop"]})
        change = result["changes"][0]
        self.assertEqual(change["changedPaths"], ["/spec/ingress"])
        self.assertEqual(change["beforeContext"]["policySpec"]["ingress"][0]["ports"][0]["port"], 8080)
        self.assertNotEqual(result["beforeSha256"], result["afterSha256"])
        self.assertEqual([old, new], saved)

    def test_selector_expansion_and_removed_rules(self):
        old = policy()
        for spec in ({"podSelector": {}, "policyTypes": ["Ingress"]},
                     {"podSelector": {"matchExpressions": [{"key": "app", "operator": "Exists"}]}, "ingress": [{}]}):
            new = deepcopy(old)
            new["spec"] = spec
            change = analyze_changes([old], [new])["changes"][0]
            self.assertEqual(change["afterContext"]["policySpec"], spec)
            self.assertEqual(change["impact"]["mode"], "namespace")

    def test_add_delete_and_namespace_move(self):
        old = policy()
        new = deepcopy(old)
        new["metadata"]["namespace"] = "other"
        result = analyze_changes([old], [new])
        self.assertEqual({c["action"] for c in result["changes"]}, {"added", "deleted"})
        self.assertEqual(result["impact"]["namespaces"], ["other", "shop"])
        self.assertEqual(analyze_changes([], [old])["changes"][0]["action"], "added")
        self.assertEqual(analyze_changes([old], [])["changes"][0]["action"], "deleted")

    def test_namespace_label_change_broadens_to_all(self):
        old = {"apiVersion": "v1", "kind": "Namespace", "metadata": {"name": "shop", "labels": {"team": "a"}}}
        new = deepcopy(old)
        new["metadata"]["labels"]["team"] = "b"
        result = analyze_changes([old], [new])
        self.assertEqual(result["impact"]["mode"], "all")
        self.assertEqual(result["changes"][0]["changedPaths"], ["/metadata/labels/team"])

    def test_workload_label_and_service_selector(self):
        for resource in (
            {"apiVersion": "apps/v1", "kind": "Deployment", "metadata": {"name": "web"},
             "spec": {"template": {"metadata": {"labels": {"app": "web"}}}}},
            {"apiVersion": "v1", "kind": "Service", "metadata": {"name": "web"}, "spec": {"selector": {"app": "web"}}},
        ):
            new = deepcopy(resource)
            if resource["kind"] == "Service":
                new["spec"]["selector"]["app"] = "other"
            else:
                new["spec"]["template"]["metadata"]["labels"]["app"] = "other"
            result = analyze_changes([resource], [new], "shop")
            self.assertEqual(result["impact"]["namespaces"], ["shop"])
            self.assertNotEqual(result["changes"][0]["beforeContext"], result["changes"][0]["afterContext"])

    def test_unknown_resources_fallback_and_no_secret_values(self):
        for kind in ("Secret", "CiliumNetworkPolicy"):
            old = {"apiVersion": "v1" if kind == "Secret" else "cilium.io/v2", "kind": kind,
                   "metadata": {"name": "private"}, "data": {"password": "OLD_PRIVATE"}}
            new = deepcopy(old)
            new["data"]["password"] = "NEW_PRIVATE"
            report = analyze_changes([old], [new])
            self.assertEqual(report["impact"]["mode"], "all")
            self.assertNotIn("OLD_PRIVATE", json.dumps(report))
            self.assertNotIn("NEW_PRIVATE", json.dumps(report))

    def test_status_and_server_metadata_ignored(self):
        old, new = policy(), policy()
        new["metadata"].update(uid="id", resourceVersion="2", generation=2, managedFields=[])
        new["status"] = {"anything": True}
        result = analyze_changes([old], [new])
        self.assertEqual(result["changes"], [])
        self.assertEqual(result["beforeSha256"], result["afterSha256"])

    def test_order_and_default_namespace_are_stable(self):
        a, b = policy(), policy()
        b["metadata"]["name"] = "second"
        result = analyze_changes([a, b], [b, a])
        self.assertEqual(result["changes"], [])
        a["metadata"].pop("namespace")
        b = deepcopy(a)
        b["metadata"]["namespace"] = "default"
        self.assertEqual(analyze_changes([a], [b])["changes"], [])

    def test_duplicate_identity_and_invalid_objects_rejected(self):
        invalid = [[policy(), policy()], [None], [{}], [{"apiVersion": "v1", "kind": "Pod", "metadata": {"generateName": "x"}}]]
        for field, value in (("namespace", []), ("labels", []), ("annotations", {"x": 2})):
            obj = policy()
            obj["metadata"][field] = value
            invalid.append([obj])
        obj = policy()
        obj["spec"] = []
        invalid.append([obj])
        for snapshot in invalid:
            with self.subTest(snapshot=snapshot), self.assertRaises(DocumentInputError):
                analyze_changes(snapshot, [])

    def test_version_change_requires_all(self):
        old, new = policy(), policy()
        old["apiVersion"] = "networking.k8s.io/v1beta1"
        result = analyze_changes([old], [new])
        self.assertEqual(len(result["changes"]), 1)
        self.assertEqual(result["changes"][0]["action"], "modified")
        self.assertEqual(result["impact"]["mode"], "all")

    def test_json_pointer_escaping(self):
        old, new = policy(), policy()
        old["metadata"]["labels"] = {"example.org/a": "x"}
        new["metadata"]["labels"] = {"example.org/a": "y"}
        self.assertIn("/metadata/labels/example.org~1a", analyze_changes([old], [new])["changes"][0]["changedPaths"])

    def test_type_changes_inside_list_are_not_hidden(self):
        old, new = policy(), policy()
        old["spec"]["ingress"][0]["ports"][0]["port"] = True
        new["spec"]["ingress"][0]["ports"][0]["port"] = 1
        self.assertEqual(analyze_changes([old], [new])["changes"][0]["changedPaths"], ["/spec/ingress"])

    def test_invalid_template_is_input_error(self):
        obj = {"apiVersion": "apps/v1", "kind": "Deployment", "metadata": {"name": "app"},
               "spec": {"template": None}}
        with self.assertRaises(DocumentInputError):
            analyze_changes([], [obj])

    def test_multidoc_list_and_cli(self):
        with tempfile.TemporaryDirectory() as temp:
            before, after = Path(temp) / "before.yaml", Path(temp) / "after.json"
            before.write_text(json.dumps(policy()) + "\n---\n", encoding="utf-8")
            after.write_text(json.dumps({"apiVersion": "v1", "kind": "List", "items": []}), encoding="utf-8")
            self.assertEqual(load_snapshot([before]), [policy()])
            output = io.StringIO()
            with redirect_stdout(output):
                code = main(["analyze-changes", "--before", str(before), "--after", str(after)])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(output.getvalue())["changes"][0]["action"], "deleted")

    def test_ambiguous_input_and_cli_error(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "input.yaml"
            for value in ("", "kind: Pod\nkind: Service", "a: &x {}\nb: *x", "[unclosed"):
                path.write_text(value, encoding="utf-8")
                with self.assertRaises(DocumentInputError):
                    load_snapshot([path])
            output = io.StringIO()
            with redirect_stdout(output):
                code = main(["analyze-changes", "--before", str(path), "--after", str(path)])
            self.assertEqual(code, 2)
            self.assertEqual(json.loads(output.getvalue())["status"], "invalid")


if __name__ == "__main__":
    unittest.main()
