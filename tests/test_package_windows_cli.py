from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.package_windows_cli import locked


class WindowsKit(unittest.TestCase):
    def test_exact_closure(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "netpolguard-0.1.0-py3-none-any.whl").write_bytes(b"test")
            pins = "rpds-py==2026.6.3"
            with self.assertRaisesRegex(ValueError, "Missing"):
                locked(root, pins)
            path = root / "rpds_py-2026.6.3-cp312-cp312-win_amd64.whl"
            path.write_bytes(b"dependency")
            self.assertEqual(locked(root, pins).count("--hash=sha256:"), 2)
            with self.assertRaisesRegex(ValueError, "Unexpected"):
                locked(root, "rpds-py==2026.9.1")
            (root / "rpds_py-2026.6.3-py3-none-any.whl").write_bytes(b"duplicate")
            with self.assertRaisesRegex(ValueError, "duplicate"):
                locked(root, pins)
