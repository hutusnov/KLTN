import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from subprocess import CompletedProcess

from netpolguard.ui import Workbench
from netpolguard.ui.guide import CATALOG, problems, scope, template


class GuideTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.ui = Workbench(self.root)

    def test_offline_examples(self):
        for key, size in zip(CATALOG, [2, 8, 21, 27, 48, 3, 4], strict=True):
            with self.subTest(sample=key):
                data = template(key)
                self.assertEqual(len(data["tam"]["relations"]), size)
                self.assertEqual("oam" in data, key != "both")
                self.assertEqual(problems(data["tam"], data.get("oam")), [])
                project = self.ui.save(data)
                action = "plan" if key == "both" else "test"
                result = self.ui.handle(
                    dict(op="run", id=project, action=action, mode="full")
                )
                self.assertEqual(
                    result["meta"]["code"],
                    int(key in ("shop", "aws", "eks")),
                    result["log"][:250],
                )

    def test_wrong_oam_and_port(self):
        data = template("minimal")
        data["tam"]["relations"][0]["port"] = 0
        self.assertTrue(problems(data["tam"])[0]["path"].endswith("/port"))
        data["tam"]["relations"][0]["port"] = 3232
        issues = self.ui.handle({"op": "check", **data})["issues"]
        self.assertTrue(any(i["code"] == "tam.mismatch" for i in issues))
        with self.assertRaises(ValueError):
            self.ui.save(data)
        with self.assertRaises(ValueError):
            self.ui.handle(dict(op="check", tam="broken: ["))

    @patch("netpolguard.ui.guide.subprocess.run")
    def test_scoped_discovery(self, run):
        selection = scope("local", ["lab", "lab"])
        for ns in ([], ["--all-namespaces"], ["*"]):
            with self.assertRaises(ValueError):
                scope("local", ns)
        with self.assertRaises(ValueError):
            self.ui.handle(dict(op="discover", confirm="local"))
        app = Workbench(self.root, discovery=selection)
        with self.assertRaises(ValueError):
            app.handle(dict(op="discover", confirm="other"))
        run.assert_not_called()
        meta = {"name": "web", "namespace": "lab"}
        labels = {"app": "web"}
        container = {
            "ports": [{"name": "http", "containerPort": 8080}],
            "env": [{"name": "private"}],
        }
        deployment = {
            "kind": "Deployment",
            "metadata": meta,
            "spec": {
                "selector": {"matchLabels": labels},
                "template": {"spec": {"containers": [container]}},
            },
        }
        service = {
            "kind": "Service",
            "metadata": meta,
            "spec": {"selector": labels, "ports": [{"port": 80, "targetPort": "http"}]},
        }
        run.side_effect = [
            CompletedProcess([], 0, json.dumps({"items": [doc]}))
            for doc in (
                deployment,
                service,
                {"kind": "NetworkPolicy", "metadata": meta},
            )
        ]
        for selection in (["other"], [], ["lab", "other"]):
            with self.assertRaises(ValueError):
                app.handle(dict(op="discover", confirm="local", namespaces=selection))
        run.assert_not_called()
        result = app.handle(dict(op="discover", confirm="local", namespaces=["lab"]))
        self.assertNotIn("private", json.dumps(result))
        self.assertEqual(
            result["hints"]["w1"], dict(ports=[(8080, "TCP")], services=["web"])
        )
        self.assertEqual(result["tam"]["relations"], [])
        self.assertEqual(result["policies"], ["lab/web"])
        self.assertEqual(run.call_count, 3)
        for call in run.call_args_list:
            self.assertEqual(
                call.args[0][:7],
                [
                    "kubectl",
                    "--context",
                    "local",
                    "--namespace",
                    "lab",
                    "--request-timeout=10s",
                    "get",
                ],
            )
