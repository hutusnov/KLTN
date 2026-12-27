import tempfile
import unittest
from pathlib import Path

from scripts.s2_context import capture
from scripts.summarize_s2 import recovered_medium_prefix


class RecoveryTests(unittest.TestCase):
    def test_missing_preflight(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "out"
            dest = root.parent / "snapshot"
            with self.assertRaises(ValueError):
                capture(root, dest)
            (root / "baseline0").mkdir(parents=True)
            with self.assertRaises(FileNotFoundError):
                capture(root, dest)
            self.assertFalse(dest.exists())

    def test_missing_marker_or_wrong_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rows = list(range(18))
            for profile, reason in (("small", "schedule"), ("medium", "layout")):
                with self.assertRaisesRegex(ValueError, reason):
                    recovered_medium_prefix(root, rows, dict(profile=profile, schedule=rows))
