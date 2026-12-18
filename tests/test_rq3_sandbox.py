import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.rq3_sandbox import DOCS, read, relocate
from scripts.bind_rq3_sandbox import bind


class SandboxTests(unittest.TestCase):
    def test_preserve_cases(self):
        data = read(DOCS / "rq3-sandbox.json")
        self.assertFalse(data["runtimeExecuted"])
        rows = data["cases"]
        original = read(DOCS / "rq3-rule-replay.json")["cases"]
        self.assertEqual(len({r["namespace"] for r in rows}), 10)
        self.assertEqual({r["case"] for r in rows}, {r["case"] for r in original if r["status"] == "proposed"})
        for row in rows:
            old, = [x for x in original if x["case"] == row["case"]]
            self.assertEqual(row["sourceOam"], old["oamSha256"])
            self.assertEqual(row["observed"], old["observed"])
            self.assertTrue(row["namespace"].startswith("npg-remediation-"))
            self.assertNotEqual(row["candidate"], old["afterSha256"])

    def test_no_unchecked_cross_namespace_rewrite(self):
        for extra in ({"namespaceSelector": {}}, {"address": "svc.old.svc"}):
            with self.assertRaises(ValueError):
                relocate({"metadata": {"namespace": "old"}, "spec": extra}, "old", "new")

    @patch("scripts.bind_rq3_sandbox.save")
    @patch("scripts.bind_rq3_sandbox.propose")
    @patch("scripts.bind_rq3_sandbox.replay")
    @patch("scripts.bind_rq3_sandbox.read")
    def test_distinct_measurements_required(self, loader, replay, propose, save):
        from netpolguard.remediation.core import digest
        policy = {"metadata": {"namespace": "npg-remediation-case00", "name": "p"}}
        row = dict(folder="case00", namespace="npg-remediation-case00", tam=digest({}),
                   fault=digest(policy), case="app/test", observed={"app/r1": "under-permission"})
        loader.side_effect = [{"cases": [row]}, {}, policy]
        replay.side_effect = [dict(runId="same", exitCode=0, drift={}),
                              dict(runId="same", exitCode=1, drift={"r1": "under-permission"})]
        with self.assertRaisesRegex(ValueError, "not reproduced"):
            bind(Path("case00"), None, None, None)
        propose.assert_not_called()
        save.assert_not_called()
