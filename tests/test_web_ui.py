"""UI parity checks with an independent CLI invocation, no Kubernetes access."""

import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from netpolguard.ui import Workbench, create_server, example

ROOT = Path(__file__).resolve().parents[1]


class WebUITests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.app = Workbench(self.root / "ui")
        self.server = create_server(self.app, 0)
        thread = threading.Thread(
            target=self.server.serve_forever, kwargs={"poll_interval": 0.03}
        )
        thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(thread.join)
        self.addCleanup(self.server.shutdown)
        self.origin = "http://" + self.server.host

    def api(self, op, *, headers=None, **data):
        req = Request(
            self.origin + "/api",
            json.dumps(dict(op=op, **data)).encode(),
            headers={
                "Content-Type": "application/json",
                "Origin": self.origin,
                "X-NetPolGuard": self.server.token,
                **(headers or {}),
            },
        )
        with urlopen(req, timeout=40) as response:
            return json.load(response)

    def test_reject_untrusted_requests(self):
        for headers in [
            {"Origin": "https://evil.invalid"},
            {"Host": "evil.invalid"},
            {"X-NetPolGuard": "bad"},
            {"Content-Type": "text/plain"},
        ]:
            with self.assertRaises(HTTPError) as e:
                self.api("state", headers=headers)
            self.assertEqual(e.exception.code, 403)
        for args in [
            dict(op="state", id="../"),
            dict(op="run", id="live", mode="full", action="test"),
            dict(op="run", mode="full", action="delete"),
            dict(op="result", run="../outside"),
        ]:
            with self.assertRaises(HTTPError) as e:
                self.api(**args)
            self.assertEqual(e.exception.code, 400)
        with urlopen(self.origin) as response:
            self.assertIn(self.server.token.encode(), response.read())
            self.assertIn(
                "frame-ancestors 'none'", response.headers["Content-Security-Policy"]
            )

    def test_parity_three_modes_and_proposal(self):
        for mode in ("full", "s1", "s2"):
            with self.subTest(mode=mode):
                result = self.api("run", action="test", mode=mode)
                uid = result["meta"]["id"]
                folder = self.app.root / "demo" / uid
                self.assertEqual(1, result["meta"]["code"])
                config = json.loads((folder / "config.json").read_text())
                config["output"] = str(self.root / ("direct-" + mode))
                independent = folder / "independent.json"
                independent.write_text(json.dumps(config))
                direct = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "netpolguard",
                        "test",
                        "-c",
                        str(independent),
                    ],
                    env=dict(os.environ, PYTHONPATH=str(ROOT / "src")),
                    capture_output=True,
                    text=True,
                    timeout=40,
                )
                self.assertEqual(direct.returncode, result["meta"]["code"])
                (report,) = Path(config["output"]).rglob("report.json")
                expected = json.loads(report.read_text())
                for k in (
                    "summary",
                    "relations",
                    "tamSha256",
                    "strategy",
                    "status",
                    "exitCode",
                ):
                    self.assertEqual(expected[k], result["report"][k])
                self.assertEqual(result, self.api("result", run=uid))
                self.assertEqual(
                    self.api("artifact", run=uid, file="oam.json"),
                    example()["samples"][mode],
                )
                if mode == "full":
                    for rid in ("r02", "r03"):
                        proposal = self.api("patch", run=uid, relation=rid)
                        self.assertIn("candidate.yaml", proposal["diff"])
                        self.assertNotEqual(
                            proposal["proposal"]["before"],
                            proposal["proposal"]["after"],
                        )
                if mode == "s2":
                    self.assertEqual(result["report"]["summary"]["untested"], 6)
                    with self.assertRaises(HTTPError):
                        self.api("patch", run=uid, relation="r02")
        self.assertEqual(len(self.api("state")["history"]), 3)

    def test_import_replay_immutable(self):
        data = example()
        data["oam"] = data["samples"]["full"]
        original = self.api("save", data=data)
        pid = original["id"]
        self.assertNotIn("samples", original["project"])
        for obs in data["oam"]["attempts"]:
            if obs["probeId"] in ("r02", "r03"):
                obs["outcome"] = "timeout" if obs["probeId"] == "r02" else "connected"
        self.assertEqual(
            self.api(
                "run",
                id=pid,
                action="test",
                mode="full",
                replay=json.dumps(data["oam"]),
            )["meta"]["code"],
            0,
        )
        data["oam"]["attempts"].pop()
        self.assertEqual(
            self.api(
                "run",
                id=pid,
                action="test",
                mode="full",
                replay=json.dumps(data["oam"]),
            )["meta"]["code"],
            3,
        )
        data["oam"]["metadata"]["tamSha256"] = "0" * 64
        self.assertEqual(
            self.api(
                "run",
                id=pid,
                action="test",
                mode="full",
                replay=json.dumps(data["oam"]),
            )["meta"]["code"],
            2,
        )
        self.assertEqual(self.api("state", id=pid)["project"], original["project"])

    def test_live_requires_confirmation(self):
        config = self.root / "lab.json"
        config.write_text(
            json.dumps(
                dict(
                    context="lab",
                    namespaces=["shop"],
                    tam=str(ROOT / "examples/tam/minimal.yaml"),
                )
            )
        )
        self.app = Workbench(self.root / "ui", config)
        self.server.app = self.app
        with patch("netpolguard.ui.cli") as cli:
            for mode, confirm in [("s1", "lab"), ("full", "wrong"), ("full", None)]:
                with self.assertRaises(HTTPError):
                    self.api(
                        "run", id="live", action="test", mode=mode, confirm=confirm
                    )
            cli.assert_not_called()
