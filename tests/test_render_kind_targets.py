import os
from pathlib import Path
import shutil
import subprocess
import unittest
from unittest.mock import patch

import yaml
from scripts.render_kind_targets import build, BRANCH
from scripts.prepare_s2 import prepare


class TargetWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.flow = yaml.safe_load(yaml.safe_dump(build()))
        cls.job = cls.flow["jobs"]["trial"]
        cls.entries = cls.job["strategy"]["matrix"]["include"]

    def test_scope(self):
        self.assertEqual(self.flow["on"], {"push": {"branches": [BRANCH]}})
        self.assertEqual(self.flow["permissions"], {"contents": "read"})
        self.assertEqual(len({row["slot"] for row in self.entries}), 14)
        self.assertEqual(self.job["strategy"]["max-parallel"], 2)
        self.assertIn("github.event.created", self.job["if"])
        steps = self.job["steps"]
        self.assertIn("kind delete cluster", steps[-2]["run"])
        self.assertEqual(steps[-1]["if"], "always()")
        self.assertIn("matrix.slot", steps[-1]["with"]["name"])

    def test_shell(self):
        bash = shutil.which("bash")
        if os.name == "nt":
            bash = Path(shutil.which("git")).parents[1] / "bin/bash.exe"
        if not bash:
            self.skipTest("Bash unavailable")
        for step in self.job["steps"]:
            if "run" in step:
                subprocess.run([bash, "-n", "-c", step["run"]], check=True)

    def test_preflight(self):
        snippet = self.job["steps"][3]["run"].split("<<'PY'\n")[1].split("\nPY\n")[0]
        self.assertIn("Unexpected relation selection", snippet)
        with patch("scripts.tea_recommender_trial.prepare", return_value=prepare("extended-small")):
            for row in self.entries:
                with self.subTest(key=row["key"]), patch.object(os, "environ", dict(os.environ, EXTENDED_CASE=row["key"],
                        PLANNED=row["planned"])), patch("scripts.tea_recommender_trial.save") as save:
                    exec(snippet, {})
                    self.assertEqual(save.call_args.args[1]["case"], row["key"])
                    os.environ["PLANNED"] = ""
                    with self.assertRaisesRegex(ValueError, "Unexpected relation"):
                        exec(snippet, {})
