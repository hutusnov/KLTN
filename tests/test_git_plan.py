import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.plan_git_change import plan
from scripts.rq2_synthetic import scenarios


@unittest.skipUnless(shutil.which("git"), "Git required")
class GitPlanTests(unittest.TestCase):
    def test_pinned_snapshots(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)

            def git(*args):
                return subprocess.check_output(["git", *args], cwd=root).decode().strip()

            git("init", "-q")
            if subprocess.call(["git", "var", "GIT_AUTHOR_IDENT"], cwd=root,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL):
                self.skipTest("Git identity required")
            _, tam, old, new = next(scenarios(False, "renamed-"))
            (root / "tam.json").write_text(json.dumps(tam))

            def save(data):
                (root / "bundle.json").write_text(json.dumps(data))
                git("add", "tam.json", "bundle.json")
                return git("commit-tree", git("write-tree"), "-m", "Snapshot")

            base, head = save(old), save(new)
            (root / "bundle.json").write_text("broken working copy")
            args = (root, base, head, "tam.json", "bundle.json")
            result = plan(*args, "relation-endpoints-v1")
            self.assertEqual(len(result["plan"]["selectedRelations"]), 4)
            self.assertIsNone(result["plan"]["fallbackReason"])
            self.assertEqual(result["headBlobs"]["bundle.json"], git("rev-parse", head + ":bundle.json"))
            self.assertEqual(plan(*args)["plan"]["selectionRule"], "namespace-endpoints-v1")
            for invalid in ("missing.json", "../bundle.json", "/bundle.json"):
                with self.assertRaises(ValueError):
                    plan(*args[:-1], invalid)
            with self.assertRaises(ValueError):
                plan(root, "HEAD", *args[2:])
