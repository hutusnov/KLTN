from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts.fixture_review import build, PINS, PREFIX


class FixtureReviewTests(unittest.TestCase):
    def run_rejection(self, answers):
        with TemporaryDirectory() as root, patch("scripts.fixture_review.git",
                                                 side_effect=answers):
            output = Path(root) / "out"
            with self.assertRaises(ValueError):
                build(Path(root), Path(root), output, "base", "head")
            self.assertFalse(output.exists())

    def test_stale_head(self):
        self.run_rejection(["other"])

    def test_moved_base(self):
        self.run_rejection(["head", "old"])

    def test_extra_file(self):
        changes = ["A\t" + PREFIX + case + ".yaml" for case in PINS]
        self.run_rejection(["head", "base", "\n".join(changes + ["A\tother"])])
