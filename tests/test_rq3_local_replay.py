import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from scripts.rq3_local_replay import read, run, ROOT


class LocalReplayTests(unittest.TestCase):
    def test_reference(self):
        docs = ROOT.parent / "docs/experiments"
        manifest = read(docs / "rq3-local-inputs.json")
        rule = read(docs / "rq3-rule-replay.json")["cases"]
        self.assertFalse(manifest["modelExecuted"])
        self.assertEqual(len(manifest["cases"]), 18)
        for row, ref in zip(manifest["cases"], rule, strict=True):
            self.assertEqual((row["case"], row["oamSha256"]), (ref["case"], ref["oamSha256"]))
            self.assertEqual("requestSha256" in row, ref["status"] in ("proposed", "selector-mismatch"))
            if "target" in row:
                self.assertEqual(list(ref["observed"]), [row["case"].split("/")[0] + "/" + row["target"]])

    @patch("scripts.rq3_local_replay.generate")
    @patch("scripts.rq3_local_replay.inputs")
    @patch("scripts.rq3_local_replay.model_request")
    def test_default_offline(self, request, inputs, generate):
        inputs.return_value = [("case01", {"case": "example", "status": "proposed"},
                                {}, {}, [{}], {"r001": "under-permission"})]
        request.return_value = {"test": True}
        with TemporaryDirectory() as base:
            dest = Path(base) / "new"
            run(None, dest, "http://127.0.0.1:11439")
            self.assertEqual(read(dest / "case01/request.json"), request.return_value)
            with self.assertRaises(FileExistsError):
                run(None, dest, "http://127.0.0.1:11439")
        generate.assert_not_called()
