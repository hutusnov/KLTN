import unittest
from scripts.rq3_paired_metrics import classify


class PairedMetricsTests(unittest.TestCase):
    def setUp(self):
        self.row = dict(before={"a": "under-permission"}, after={},
                        diagnosticBefore={"b": "under-permission"},
                        diagnosticAfter={"b": "under-permission"}, outcome=dict(completeEvidence=True))

    def test_persistent_not_new(self):
        result = classify(self.row)
        self.assertTrue(result["verifiedInTam"])
        self.assertFalse(result["allMeasuredRestored"])
        self.assertEqual(result["persistentOutsideTam"], ["b"])
        self.assertEqual(result["newOutsideTam"], [])

    def test_fix_with_new_drift(self):
        self.row["after"]["c"] = "over-permission"
        self.row["diagnosticAfter"]["b"] = "over-permission"
        result = classify(self.row)
        self.assertTrue(result["targetsRestored"])
        self.assertFalse(result["verifiedInTam"])
        self.assertEqual(result["newInTam"], ["c"])
        self.assertEqual(result["newOutsideTam"], ["b"])

    def test_incomplete(self):
        self.row["outcome"]["completeEvidence"] = False
        with self.assertRaises(ValueError):
            classify(self.row)

    def test_offline_originals(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from scripts.rq3_paired_metrics import original, ORIGINALS

        with TemporaryDirectory() as folder, patch("subprocess.check_output") as git:
            root = Path(folder)
            with self.assertRaisesRegex(ValueError, "Unknown proposal"):
                original("../other", root)
            for path in ORIGINALS:
                with self.assertRaises(FileNotFoundError):
                    original(path, root)
                (root / path).parent.mkdir(exist_ok=True)
                (root / path).write_bytes(b"{}")
                with self.assertRaisesRegex(ValueError, "digest"):
                    original(path, root)
            git.assert_not_called()
