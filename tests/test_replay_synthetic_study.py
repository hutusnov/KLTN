from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from scripts.replay_synthetic_study import collect


class StudyTests(TestCase):
    def test_incomplete_study(self):
        with self.assertRaisesRegex(ValueError, "Missing scenarios"):
            collect(Path("."), [])

    def test_reject_modified_archive_before_extraction(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "sample.zip").write_bytes(b"changed")
            item = dict(layout="single", case="remove", archive="sample.zip", sha256="0" * 64)
            with self.assertRaisesRegex(ValueError, "Archive digest"):
                collect(root, [item])

    def test_unknown_layout(self):
        with self.assertRaisesRegex(ValueError, "unknown scenario"):
            collect(Path("."), [dict(layout="invalid", case="remove")])

    def test_duplicate_slot_before_reading_archive(self):
        with self.assertRaisesRegex(ValueError, "Duplicate scenario"):
            collect(Path("."), [dict(layout="split", case="remove")] * 2)
