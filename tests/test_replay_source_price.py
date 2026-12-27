import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.replay_source_price import HASHES, RUN, verify


class SourcePriceTests(unittest.TestCase):
    def test_wrong_archive_rejected_before_extraction(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            name = next(iter(HASHES))
            (root / f"NetPolGuard-{name}-{RUN}-1.zip").write_bytes(b"wrong run")
            with self.assertRaisesRegex(ValueError, name):
                verify(root, root / "out")
            self.assertFalse((root / "out").exists())
