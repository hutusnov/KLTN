import tarfile
import tempfile
import unittest
from pathlib import Path

from scripts.scale_checkpoint import sha, verify_archive


class CheckpointTests(unittest.TestCase):
    def test_rejects_changed_or_unarchived_contents(self):
        with tempfile.TemporaryDirectory() as path:
            d = Path(path)
            (d / "baseline0").mkdir()
            f = d / "file.json"
            f.write_text("original")
            archive = d / "baseline0/data.tar.xz"
            with tarfile.open(archive, "w:xz") as t:
                t.add(f, arcname=f.name)
            (archive.parent / "sha.txt").write_text(sha(archive))
            self.assertEqual(verify_archive(d, "baseline0")[1], {f.name})
            f.write_text("altered")
            with self.assertRaises(ValueError):
                verify_archive(d, "baseline0")
            f.write_text("original")
            archive.write_bytes(b"bad")
            with self.assertRaises(ValueError):
                verify_archive(d, "baseline0")
