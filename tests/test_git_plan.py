import json
import os
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from scripts.plan_git_change import plan
from scripts.rq2_synthetic import scenarios


@unittest.skipUnless(shutil.which("git"), "Git required")
class GitPlanTests(unittest.TestCase):
    def test_pinned_snapshots(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)

            # Isolate the throwaway repository from the developer's index, hooks
            # and credentials. These synthetic commits never leave the fixture.
            env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
            env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
                       GIT_AUTHOR_NAME="Snapshot fixture", GIT_AUTHOR_EMAIL="fixture@example.invalid",
                       GIT_COMMITTER_NAME="Snapshot fixture", GIT_COMMITTER_EMAIL="fixture@example.invalid")

            self.enterContext(patch.dict(os.environ, env, clear=True))

            def git(*args):
                return subprocess.check_output(["git", *args], cwd=root, env=env).decode().strip()

            git("init", "-q", "--object-format=sha1")
            _, tam, old, new = next(scenarios(False, "renamed-"))
            (root / "tam.json").write_text(json.dumps(tam))

            def save(data):
                (root / "bundle.json").write_text(json.dumps(data))
                git("add", "tam.json", "bundle.json")
                return git("commit-tree", git("write-tree"), "-m", "Snapshot")

            base, head = save(old), save(new)
            git("update-ref", "refs/heads/fixture", head)
            git("symbolic-ref", "HEAD", "refs/heads/fixture")
            git("update-ref", "refs/heads/fixture", base, head)
            self.assertEqual(git("rev-parse", "HEAD"), base)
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
            for ref in ("HEAD", "refs/heads/fixture", head[:12], git("rev-parse", head + "^{tree}")):
                with self.subTest(ref=ref), self.assertRaises(ValueError):
                    plan(root, ref, *args[2:])
