import json
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from netpolguard.ui import Workbench
from netpolguard.ui.guide import inventory


class GuidedMeasurement(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        cfg = {"context": "isolated", "kubeconfig": "kube", "targets": {}}
        docs = []
        for app in ("teastore", "online-boutique"):
            folder = Path("benchmarks/applications", app, "generated").resolve()
            cfg["targets"]["kltn-s4-" + app] = {
                k: str(folder / (v + ".json"))
                for k, v in [
                    ("tam", "tam"),
                    ("controls", "controls"),
                    ("manifest", "app"),
                ]
            }
            docs.extend(
                json.loads((folder / "app.json").read_text(encoding="utf8"))["items"]
            )
        self.info = inventory(docs)
        self.draft = deepcopy(self.info["tam"])
        self.ids = {w["name"]: w["id"] for w in self.draft["workloads"]}
        self.draft["relations"] = [
            dict(
                id="r1",
                source=self.ids["teastore-webui"],
                destination=self.ids["teastore-auth"],
                protocol="TCP",
                port=8080,
                expected="deny",
            )
        ]
        (self.root / "kube").write_text("test")
        profile = self.root / "profile.json"
        profile.write_text(json.dumps(cfg))
        self.selection = dict(context="isolated", namespaces=list(cfg["targets"]))
        self.ui = Workbench(
            self.root / "data", discovery=self.selection, probe_profile=profile
        )
        self.body = dict(op="prepare", name="test", confirm="isolated", tam=self.draft)
        mock = patch("netpolguard.ui.discover", return_value=self.info)
        mock.start()
        self.addCleanup(mock.stop)

    def test_plan_and_confirm(self):
        project = self.ui.handle(self.body)["id"]
        state = self.ui.state(project)["project"]
        self.assertEqual(len(state["tam"]["workloads"]), 3)
        self.assertEqual(state["tam"]["relations"], self.draft["relations"])
        plan = self.ui.run(project, "full", "plan")
        self.assertEqual(plan["meta"]["code"], 0, plan["log"])
        with patch("netpolguard.ui.cli", return_value=(0, "ok")) as cli:
            for mode, confirm, replay in [
                ("s2", "isolated", None),
                ("full", "wrong", None),
                ("full", "isolated", "{}"),
            ]:
                with self.assertRaises(ValueError):
                    self.ui.run(project, mode, "test", confirm, replay)
            cli.assert_not_called()
            self.ui.run(project, "full", "test", "isolated")
            args, kube = cli.call_args.args
            self.assertIn("--live", args)
            self.assertEqual(kube, self.root / "kube")
            (self.root / "kube").write_text("changed")
            with self.assertRaises(ValueError):
                self.ui.run(project, "full", "test", "isolated")
            cli.assert_called_once()

    def test_read_only_and_forgery(self):
        readonly = Workbench(self.root / "other", discovery=self.selection)
        with self.assertRaises(ValueError):
            readonly.handle(self.body)
        for field, value in [
            ("namespace", "kube-system"),
            ("matchLabels", {"spoofed": "yes"}),
        ]:
            body = deepcopy(self.body)
            next(w for w in body["tam"]["workloads"] if w["name"] == "teastore-auth")[
                field
            ] = value
            with self.assertRaises(ValueError):
                self.ui.handle(body)
        self.draft["relations"][0]["port"] = 22
        with self.assertRaises(ValueError):
            self.ui.handle(self.body)

    def test_cross_namespace_and_mixed_controls(self):
        self.draft["relations"][0]["source"] = self.ids["frontend"]
        project = self.ui.handle(self.body)["id"]
        self.assertEqual(len(self.ui.state(project)["project"]["namespaces"]), 2)
        self.draft["relations"].append(
            dict(
                id="r2",
                source=self.ids["frontend"],
                destination=self.ids["cartservice"],
                protocol="TCP",
                port=7070,
                expected="allow",
            )
        )
        project = self.ui.handle(self.body)["id"]
        self.assertEqual(len(self.ui.state(project)["project"]["children"]), 2)
        with self.assertRaisesRegex(ValueError, "namespace"):
            self.ui.handle({**self.body, "split": False})

    def test_batch_uses_separate_witnesses_and_retains_history(self):
        self.draft["relations"].append(
            dict(
                id="r2",
                source=self.ids["frontend"],
                destination=self.ids["cartservice"],
                protocol="TCP",
                port=7070,
                expected="allow",
            )
        )
        project = self.ui.handle({**self.body, "split": True})["id"]
        state = self.ui.state(project)
        self.assertEqual(len(state["project"]["children"]), 2)
        request = dict(op="run", id=project, mode="full", action="test")
        with self.assertRaises(ValueError):
            self.ui.handle(request)
        with patch("netpolguard.ui.cli", return_value=(0, "ok")) as cli:
            result = self.ui.handle({**request, "confirm": "isolated"})
            self.assertEqual(cli.call_count, 2)
            self.assertEqual(result["status"], "incomplete")
            self.assertEqual(len(result["summary"]["unconfirmed"]), 2)
            self.assertEqual(self.ui.state(project)["batch"], result)
            for call, item in zip(cli.call_args_list, result["items"]):
                path = Path(call.args[0][2]).parent
                control = json.loads((path / "controls.json").read_text())
                self.assertEqual(item["target"], control["sentinel"]["namespace"])
                self.assertEqual(
                    self.ui.state(item["id"])["history"][0]["id"], item["meta"]["id"]
                )

    def test_batch_verdict_requires_all_destinations(self):
        self.draft["relations"].append(dict(
            id="r2", source=self.ids["frontend"], destination=self.ids["cartservice"],
            protocol="TCP", port=7070, expected="allow",
        ))
        project = self.ui.handle(self.body)["id"]
        request = dict(op="run", id=project, mode="full", action="test", confirm="isolated")
        def result(i, code):
            rel = self.draft["relations"][i]
            return dict(log="", meta=dict(code=code), report=dict(
                runtimeExecuted=True, runtimeStatus="complete", exitCode=code,
                relations=[dict(**rel, relationId=rel["id"],
                    classification="under-permission" if code else "match")],
            ))
        for codes, status in [([0, 0], "pass"), ([1, 0], "drift"), ([3], "incomplete")]:
            with patch.object(self.ui, "run", side_effect=[result(i,c) for i,c in enumerate(codes)]):
                data = self.ui.handle(request)
            self.assertEqual(data["status"], status)
            self.assertEqual(len(data["pendingTargets"]), 2-len(codes))
        with patch.object(self.ui, "run", return_value=result(0,0)):
            self.assertEqual(self.ui.handle(request)["status"], "incomplete")
        def cancel(*args):
            self.ui.active["cancel"] = True
            return result(0,0)
        with patch.object(self.ui, "run", side_effect=cancel):
            data = self.ui.handle(request)
        self.assertEqual(data["status"], "incomplete")
        self.assertEqual(data["summary"]["unconfirmed"], ["r2"])

    def test_change_aware_modes_need_snapshots(self):
        project = self.ui.handle(self.body)["id"]
        manifest = Path("benchmarks/applications/teastore/generated/baseline.json")
        policy = next(
            p
            for p in json.loads(manifest.read_text())["items"]
            if p["metadata"]["name"] == "app-teastore-auth"
        )
        prior = deepcopy(policy)
        prior["spec"]["ingress"] = []
        request = dict(op="run", id=project, action="plan")
        for mode in ("s1", "s2"):
            with self.assertRaises(ValueError):
                self.ui.handle({**request, "mode": mode})
            result = self.ui.handle(
                {
                    **request,
                    "mode": mode,
                    "changes": dict(
                        before=json.dumps(prior), after=json.dumps(policy), sameTam=True
                    ),
                }
            )
            self.assertEqual(result["meta"]["code"], 0, result["log"])
            self.assertIn("change-aware", result["log"])

    def test_cancel_bound_to_active_project(self):
        import time
        from netpolguard.runtime import progress

        self.ui.active = dict(
            project="demo", ticket="current", folder=self.root, start=time.monotonic()
        )
        with self.assertRaises(ValueError):
            self.ui.handle(dict(op="cancel", ticket="stale"))
        with patch.object(progress, "_folder", str(self.root)):
            progress.checkpoint("probeWindow", 1, 2)
            self.assertEqual(self.ui.handle(dict(op="progress"))["done"], 1)
            self.ui.handle(dict(op="cancel", ticket="current"))
            with self.assertRaises(ValueError):
                progress.checkpoint()
            progress.checkpoint("cleanup")
            progress.checkpoint("finished")

    def test_local_model_is_opt_in_and_requires_review(self):
        with self.assertRaises(ValueError):
            Workbench(
                self.root / "denied", model="test:1b", endpoint="https://example.org"
            )
        app = Workbench(
            self.root / "model", model="test:1b", endpoint="http://127.0.0.1:11434"
        )
        run = app.handle(dict(op="run", action="test", mode="full"))
        request = dict(op="patch", useModel=True, run=run["meta"]["id"], relation="r02")
        candidate = deepcopy(app.state("demo")["project"]["policy"])
        candidate["spec"]["ingress"][0]["from"][0]["podSelector"]["matchLabels"][
            "app"
        ] = "checkout"
        response = dict(
            done=True,
            done_reason="stop",
            message=dict(
                content=json.dumps(
                    dict(explanation="Restore checkout.", policy=candidate)
                )
            ),
        )
        replies = [
            {"models": [{"name": "test:1b", "digest": "sha256:test"}]},
            {"details": {"family": "test"}},
            {"version": "test"},
            response,
        ]
        with patch("netpolguard.remediation.local.exchange", side_effect=replies):
            result = app.handle(request)
        self.assertEqual(result["proposal"]["provenance"]["provider"], "ollama-local")
        self.assertEqual(result["proposal"]["after"], candidate)
        self.assertEqual(app.state("demo")["history"][0], run["meta"])
        request["relation"] = "r03"
        with patch("netpolguard.remediation.local.exchange", side_effect=replies):
            self.assertEqual(app.handle(request)["proposal"]["after"], candidate)
        candidate["spec"]["ingress"] = []
        response["message"]["content"] = json.dumps(
            dict(explanation="Empty ingress", policy=candidate)
        )
        with patch("netpolguard.remediation.local.exchange", side_effect=replies):
            with self.assertRaisesRegex(ValueError, "chưa bổ sung quyền cho r03"):
                app.handle(request)
        self.assertEqual(app.state("demo")["history"][0], run["meta"])

    def test_profile_only_launch_and_metadata_directories(self):
        from argparse import Namespace
        from netpolguard.ui import serve

        args = Namespace(
            probe_profile=self.root / "profile.json",
            data_dir=self.root / "data2",
            discover_context=None,
            namespace=None,
            live_config=None,
            port=0,
            no_browser=True,
        )
        with patch("netpolguard.ui.create_server") as factory:
            self.assertEqual(serve(args), 0)
            app = factory.call_args.args[0]
            self.assertEqual(app.discovery, self.selection)
            (app.root / ".kube").mkdir()
            (app.root / ".kube" / "project.json").write_text("invalid")
            self.assertEqual(list(app.state("demo")["projects"]), ["demo"])
