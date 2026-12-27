from hashlib import sha256
from io import BytesIO
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from scripts.replay_large_archives import unpack


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def run_archive(self, name="initial/passed.json", body=b'{"verified":true}',
                    outer=None, inner=None):
        buf = BytesIO()
        with tarfile.open(fileobj=buf, mode="w:xz") as tar:
            info = tarfile.TarInfo(name)
            info.size = len(body)
            tar.addfile(info, BytesIO(body))
        path = self.root / "package.zip"
        with ZipFile(path, "w") as archive:
            archive.writestr("batch/open/data.tar.xz", buf.getvalue())
            archive.writestr("batch/open/sha256", inner or sha256(buf.getvalue()).hexdigest())
        return unpack(path, outer or sha256(path.read_bytes()).hexdigest(), self.root / "work")

    def test_verified_opening(self):
        self.assertEqual(self.run_archive(), self.root / "work/out")

    def test_digest_checks(self):
        with self.assertRaisesRegex(ValueError, "Archive digest"):
            self.run_archive(outer="bad")
        with self.assertRaisesRegex(ValueError, "Block digest"):
            self.run_archive(inner="bad")

    def test_opening_must_be_verified(self):
        with self.assertRaisesRegex(ValueError, "Open network"):
            self.run_archive(body=b'{"verified":false}')

    def test_outside_destination(self):
        with self.assertRaisesRegex(ValueError, "Unsafe path"):
            self.run_archive(name="out/../../outside")
        self.assertFalse((self.root / "outside").exists())
