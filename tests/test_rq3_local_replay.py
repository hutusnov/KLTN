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

    @patch("scripts.rq3_local_replay.generate")
    def test_changed_manifest_stops_before_generation(self, generate):
        with TemporaryDirectory() as tmp:
            packet = Path(tmp)
            (packet / "manifest.json").write_text("{}", encoding="utf8")
            with self.assertRaisesRegex(ValueError, "manifest changed"):
                run(packet, packet / "output", "http://127.0.0.1:11439", prepare_only=False, packet=True)
            self.assertFalse((packet / "output").exists())
        generate.assert_not_called()

    @patch("scripts.rq3_local_replay.generate")
    @patch("scripts.rq3_local_replay.verified_packet")
    def test_packet_default_does_not_infer(self, verified, generate):
        from contextlib import redirect_stdout
        from io import StringIO
        jobs = [(r, None if "skip" in r else ({}, {}, {}, r["target"])) for r in
                read(ROOT.parent / "docs/experiments/rq3-local-inputs.json")["cases"]]
        verified.return_value = jobs
        generate.return_value = {"status": "failed", "modelInvoked": False}
        with TemporaryDirectory() as tmp, redirect_stdout(StringIO()):
            dest = Path(tmp) / "verified"
            run(None, dest, "http://127.0.0.1:11439", packet=True)
            generate.assert_not_called()
            self.assertTrue(read(dest / "summary.json")["verificationOnly"])
            rows = run(None, Path(tmp) / "infer", "http://127.0.0.1:11439", prepare_only=False, packet=True)
            self.assertEqual(generate.call_count, 12)
            self.assertEqual(sum("skip" in r for r in rows), 6)
            self.assertEqual([r["target"] for r in rows if "local" in r],
                             [call.args[3] for call in generate.call_args_list])
