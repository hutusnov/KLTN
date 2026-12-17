import tempfile
import unittest
from pathlib import Path

from scripts.rq1_selector_transfer import ROOT, audit, read, transfer


class SelectorTransferTests(unittest.TestCase):
    def test_recompute_from_published_selectors(self):
        data = read(ROOT.parent / "docs/experiments/rq1-selector-transfer.json")
        self.assertFalse(data["runtimeExecuted"])
        self.assertFalse(data["independentLabels"])
        self.assertEqual([x["operator"] for x in data["examples"]], ["M01", "M08"])
        for example in data["examples"]:
            self.assertEqual(len(example["results"]), 2)
            for result in example["results"]:
                folder = ROOT / "extended-candidates-v2" / result["application"]
                self.assertEqual(transfer(folder, result["analogousCase"], example["operator"],
                                          example["selector"]), result)
                self.assertTrue(result["sameModeledAccess"])

    def test_selector_that_still_matches_is_distinguished(self):
        folder = ROOT / "extended-candidates-v2/teastore"
        selector = {"matchLabels": {"npg-application": "teastore"}}
        result = transfer(folder, "peer-mismatch", "M08", selector)
        self.assertFalse(result["sameModeledAccess"])
        self.assertEqual(result["modeledDrift"], {})

    def test_reject_wrong_archive(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "different.zip"
            p.write_bytes(b"wrong")
            with self.assertRaisesRegex(ValueError, "Unexpected archive"):
                audit(p)
