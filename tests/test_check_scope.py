import io
import json
import unittest
from contextlib import redirect_stdout
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from netpolguard.cli import main
from netpolguard.scope import resolve
from scripts.synthetic_lab import generate
from scripts.ticket_scale import scaled


class ScopeTests(unittest.TestCase):
    def setUp(self):
        _, f = next(generate(True))
        self.tam, self.controls, self.objects = f["tam"], f["controls"], f["before"]["items"]
        self.source = next(d for d in self.objects if d["kind"] == "Deployment"
                           and d["metadata"]["name"] == self.tam["workloads"][0]["name"])

    def check_scope(self):
        return resolve(self.tam, self.controls, self.objects)

    def test_same_label_in_other_namespace_is_not_a_match(self):
        clone = deepcopy(self.source)
        clone["metadata"]["namespace"] = "unrelated"
        self.objects.append(clone)
        row = self.check_scope()
        self.assertEqual(row["resolved"]["client"]["deployment"], "npg-split-client")
        self.assertEqual(row["fullPairs"], 9)
        self.assertFalse(row["runtimeExecuted"])
        self.assertEqual(row["ciVerdict"], "not-evaluated")

    def test_selector_matches_foreign_deployment(self):
        self.source["metadata"]["name"] = "foreign"
        with self.assertRaisesRegex(ValueError, "resolves to foreign"):
            self.check_scope()

    def test_host_network_only_blocks_selected_deployments(self):
        clone = deepcopy(self.source)
        clone["metadata"]["name"] = "unrelated"
        template = clone["spec"]["template"]
        template["metadata"]["labels"] = {"app": "unrelated"}
        template.setdefault("spec", {})["hostNetwork"] = True
        self.objects.append(clone)
        self.assertEqual(self.check_scope()["fullPairs"], 9)
        spec = self.source["spec"]["template"].setdefault("spec", {})
        for value in (True, "false", 0, None):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "hostNetwork"):
                spec["hostNetwork"] = value
                self.check_scope()
        spec["hostNetwork"] = False
        self.assertEqual(self.check_scope()["fullPairs"], 9)

    def test_host_network_sentinel_is_rejected(self):
        sentinel = self.controls["sentinel"]
        target, = [d for d in self.objects if d["kind"] == "Deployment"
                   and d["metadata"]["namespace"] == sentinel["namespace"]
                   and sentinel["podSelector"].items() <= d["spec"]["template"]["metadata"]["labels"].items()]
        target["spec"]["template"].setdefault("spec", {})["hostNetwork"] = True
        with self.assertRaisesRegex(ValueError, "hostNetwork"):
            self.check_scope()

    def test_zero_replicas(self):
        self.source["spec"]["replicas"] = 0
        with self.assertRaisesRegex(ValueError, "No replicas"):
            self.check_scope()

    def test_sentinel_overlaps_workload(self):
        w = self.tam["workloads"][0]
        self.controls["sentinel"].update(namespace=w["namespace"], podSelector=w["matchLabels"])
        with self.assertRaisesRegex(ValueError, "Overlapping Deployment"):
            self.check_scope()

    def test_malformed_control_source(self):
        self.controls["listenerSource"] = []
        with self.assertRaises(ValueError):
            self.check_scope()

    def test_joint_snapshot_keeps_application_counts_separate(self):
        from scripts.prepare_s2 import prepare

        for profile, tea, shop in (("small", 56, 27), ("medium", 356, 117)):
            snapshot = prepare(profile)
            selected = {}
            for app, pairs in (("teastore", tea), ("online-boutique", shop)):
                data = snapshot["inputs"][app]
                result = resolve(data["tam"], data["controls"], snapshot["before"])
                self.assertEqual(result["fullPairs"], pairs)
                selected[app] = {(v["namespace"], v["deployment"]) for v in result["resolved"].values()}
            self.assertTrue(selected["teastore"].isdisjoint(selected["online-boutique"]))

    def test_scale_counts(self):
        for n, expected in [(10, 29), (25, 89), (50, 189)]:
            f = scaled(f"scale-{n}")
            self.assertEqual(resolve(f["tam"], f["controls"], f["before"]["items"])["fullPairs"], expected)

    def test_cli_ambiguous_selector(self):
        clone = deepcopy(self.source)
        clone["metadata"]["name"] = "second"
        self.objects.append(clone)
        with TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()) as log:
            args = ["check-scope"]
            for flag, data in [("tam", self.tam), ("controls", self.controls), ("manifests", self.objects)]:
                path = Path(tmp) / (flag + ".json")
                path.write_text(json.dumps(data), encoding="utf8")
                args.extend(["--" + flag, str(path)])
            self.assertEqual(main(args), 2)
            self.assertIn("found 2", json.loads(log.getvalue())["error"])
