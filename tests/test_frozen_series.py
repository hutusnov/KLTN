import hashlib
from pathlib import Path
import tempfile
import unittest
from scripts.replay_frozen_series import check_files, compare


class FrozenSeriesTests(unittest.TestCase):
    def test_manifest_covers_every_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path / "trial").mkdir()
            doc = path / "trial" / "report.json"
            doc.write_bytes(b"{}")
            entry = hashlib.sha256(b"{}").hexdigest() + "  ./trial/report.json\n"
            (path / "SHA256SUMS").write_bytes(entry.encode())
            check_files(path)
            doc.write_bytes(b"[]")
            with self.assertRaises(ValueError):
                check_files(path)
            doc.write_bytes(b"{}")
            (path / "unlisted").touch()
            with self.assertRaises(ValueError):
                check_files(path)

    def test_two_methods_require_same_fault(self):
        rows = [
            dict(application=a, method=m, before={"a": "under-permission"}, diagnosticBefore={})
            for a in ("tea", "catalog")
            for m in ("rule", "model")
        ]
        self.assertEqual(len(compare(rows)), 4)
        with self.assertRaises(ValueError):
            compare(rows[:-1] + [rows[0]])
        rows[0]["diagnosticBefore"] = {"x": "under-permission"}
        with self.assertRaises(ValueError):
            compare(rows)
