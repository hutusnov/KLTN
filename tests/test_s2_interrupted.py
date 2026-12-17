import json
from pathlib import Path
import tempfile
import unittest

from scripts.summarize_s2 import interrupted_prefix


class InterruptedTests(unittest.TestCase):
    def test_requires_exact_prefix_and_failed_restoration(self):
        rows = [dict(index=i, round=3, key=str(i)) for i in range(4)]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for i in range(2):
                folder = root / f"case{i:02d}"
                folder.mkdir()
                (folder / "verified.json").touch()
            failed = root / "case02"
            stage = failed / "restored/app"
            stage.mkdir(parents=True)
            (failed / "order.json").write_text(json.dumps(rows[2]))
            with self.assertRaisesRegex(ValueError, "failure evidence"):
                interrupted_prefix(root, rows, ["app"])
            (stage / "evidence.json").write_text(json.dumps(dict(status="failed", error="EOF", runId="r")))
            prefix, excluded = interrupted_prefix(root, rows, ["app"])
            self.assertEqual(prefix, rows[:2])
            self.assertEqual(excluded["index"], 2)
            self.assertEqual(excluded["failedRestorationRuns"], {"app": "r"})
            (root / "complete.json").touch()
            with self.assertRaisesRegex(ValueError, "completed"):
                interrupted_prefix(root, rows, ["app"])

    def test_cannot_skip_unverified_trial(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "case01").mkdir()
            (root / "case01/verified.json").touch()
            with self.assertRaisesRegex(ValueError, "Invalid verified prefix"):
                interrupted_prefix(root, [{"index": 0}, {"index": 1}], ["app"])
