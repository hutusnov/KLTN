from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.package_demo_windows import build


class OfflineDemo(unittest.TestCase):
    def test_missing_and_extra_wheel(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(ValueError, "Missing wheels"):
                build(None, None, root, root / "out")
            (root / "other-1-py3-none-any.whl").touch()
            with self.assertRaisesRegex(ValueError, "other-1"):
                build(None, None, root, root / "out")
            self.assertFalse((root / "out").exists())
