"""Exercise dispatch checks and command routing without running a cluster."""
from itertools import product
import os
from pathlib import Path
import shutil
import subprocess
import unittest
import yaml


class FrozenDispatch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[1] / ".github/workflows/scope-retry.yml"
        cls.workflow = yaml.load(path.read_bytes(), Loader=yaml.BaseLoader)
        cls.steps = cls.workflow["jobs"]["trial"]["steps"]

    def test_manual_read_only_and_cleanup(self):
        self.assertEqual(set(self.workflow["on"]), {"workflow_dispatch"})
        self.assertEqual(self.workflow["permissions"], {"contents": "read"})
        steps = {s.get("name"): i for i, s in enumerate(self.steps)}
        self.assertLess(steps["Validate frozen proposal before cluster creation"], steps["Create disposable cluster"])
        pinned = self.steps[steps["Read pinned proposal data"]]["with"]
        self.assertEqual(pinned["ref"], "89c41ba8501faae1449537edfa27b5e0238f3f3f")
        self.assertEqual(pinned["persist-credentials"], "false")
        self.assertIn("always()", self.steps[-2]["if"])
        self.assertIn("kind delete cluster", self.steps[-2]["run"])
        self.assertEqual(self.steps[-1]["if"], "always()")

    def test_gate_and_routing(self):
        bash = shutil.which("bash")
        if os.name == "nt" and shutil.which("git"):
            bash = Path(shutil.which("git")).parents[1] / "bin/bash.exe"
        if not bash or not Path(bash).exists():
            self.skipTest("Bash unavailable")
        body = next(s["run"] for s in self.steps if s.get("name", "").startswith("Run isolated"))
        for method, scenario, confirm in product(("disabled", "model", "rule", "invalid"),
                                                ("tea-patch", "catalog-patch", "warning"), ("true", "false")):
            env = dict(os.environ, METHOD=method, SCENARIO=scenario, CONFIRMED=confirm, KUBECONFIG="unused")
            expected = (method == "disabled" and confirm == "false") or (
                method in ("rule", "model") and scenario != "warning" and confirm == "true")
            result = subprocess.run([bash, "-c", self.steps[0]["run"]], env=env)
            self.assertEqual(result.returncode == 0, expected, (method, scenario, confirm))
            if expected and method != "disabled":
                lines = subprocess.check_output([bash, "-c", 'python() { echo "$@"; }\n' + body],
                                                env=env, text=True).splitlines()
                self.assertEqual(len(lines), 2)
                for line in lines:
                    self.assertIn("--frozen-method " + method, line)
                    self.assertEqual("--catalog" in line, scenario == "catalog-patch")
                self.assertIn("--execute-isolated-lab", lines[0])
                self.assertNotIn("--execute-isolated-lab", lines[1])

    def test_extended_dispatch(self):
        bash = shutil.which("bash")
        if os.name == "nt" and shutil.which("git"):
            bash = Path(shutil.which("git")).parents[1] / "bin/bash.exe"
        if not bash or not Path(bash).exists():
            self.skipTest("Bash unavailable")
        names = [s.get("name", "") for s in self.steps]
        self.assertLess(names.index("Validate extended case before cluster creation"),
                        names.index("Create disposable cluster"))
        key = "teastore/app-teastore-db/extra-peer"
        base = dict(os.environ, METHOD="disabled", CONFIRMED="false", SCENARIO="extended",
                    EXTENDED_CASE=key, KUBECONFIG="unused")
        for change in (dict(EXTENDED_CASE=""), dict(EXTENDED_CASE=key + "; exit 0"),
                       dict(SCENARIO="catalog"), dict(METHOD="rule", CONFIRMED="true")):
            result = subprocess.run([bash, "-c", self.steps[0]["run"]], env={**base, **change})
            self.assertNotEqual(result.returncode, 0)
        body = next(s["run"] for s in self.steps if s.get("name", "").startswith("Run isolated"))
        code = self.steps[0]["run"] + '\npython() { echo "$@"; }\n' + body
        lines = subprocess.check_output([bash, "-c", code], env=base, text=True).splitlines()
        self.assertEqual(lines, [
            "-m scripts.tea_recommender_trial evidence/trial unused --case " + key,
            "-m scripts.tea_recommender_trial evidence/trial --case " + key])
