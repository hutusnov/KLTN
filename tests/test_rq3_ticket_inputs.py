import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from scripts import rq3_ticket_inputs as mod


class TicketInputs(unittest.TestCase):
    def test_manifest_alignment(self):
        rules = mod.read(mod.DOCS / "rq3-ticket-rules.json")["trials"]
        rows = mod.read(mod.FROZEN)["cases"]
        self.assertEqual(len(rows), 9)
        self.assertEqual(len({r["case"] for r in rows}), 9)
        self.assertEqual(sum("skip" not in r for r in rows), 6)
        for item in rows:
            ref = next(r for r in rules if r["case"] == item["case"])
            for k in ("run", "tamSha256", "oamSha256"):
                self.assertEqual(item[k], ref[k])
            self.assertEqual(item["alerts"], ref["observed"])
            if "skip" in item:
                self.assertEqual(item["skip"], ref["status"])
            else:
                self.assertEqual(item["alerts"].keys(), {item["target"]})

    def test_corrupt_packet_never_contacts_model(self):
        with TemporaryDirectory() as d, patch.object(mod, "exchange") as exchange:
            packet = Path(d)
            manifest = mod.read(mod.FROZEN)
            mod.save(packet / "manifest.json", manifest)
            case = packet / manifest["cases"][0]["case"]
            case.mkdir()
            mod.save(case / "tam.json", {})
            with self.assertRaisesRegex(ValueError, "Changed tam"):
                mod.infer(packet, packet / "out", "http://127.0.0.1:11439")
            exchange.assert_not_called()

    def test_local_only_and_digest(self):
        jobs = [({"case": "test", "alerts": {"r": "under-permission"}}, ({}, {}, {}, "r"))]
        with TemporaryDirectory() as d, patch.object(mod, "verify", return_value=jobs), \
                patch.object(mod, "exchange") as exchange, patch.object(mod, "generate") as generate:
            out = Path(d) / "out"
            with self.assertRaises(ValueError):
                mod.infer(None, out, "https://example.org")
            exchange.assert_not_called()
            exchange.return_value = {"models": [{"name": mod.MODEL, "digest": "initial"}]}
            with self.assertRaisesRegex(ValueError, "Unexpected Qwen3 version"):
                mod.infer(None, out, "http://127.0.0.1:11439")
            generate.assert_not_called()
            exchange.return_value["models"][0]["digest"] = mod.MODEL_DIGEST
            generate.return_value = {"modelDigest": "changed"}
            with self.assertRaisesRegex(ValueError, "Model changed"):
                mod.infer(None, out, "http://127.0.0.1:11439")
            generate.assert_called_once()

    def test_digest_checked_before_sending_prompt(self):
        with TemporaryDirectory() as d, patch("netpolguard.remediation.local.model_request", return_value={}), \
                patch("netpolguard.remediation.local.exchange") as exchange:
            exchange.return_value = {"models": [{"name": mod.MODEL, "digest": "other"}]}
            result = mod.generate({}, {}, {}, "x", mod.MODEL, "http://127.0.0.1:11439",
                                  Path(d) / "trial", expected_digest=mod.MODEL_DIGEST)
            self.assertFalse(result["modelInvoked"])
            self.assertEqual(result["status"], "failed")
            self.assertIn("digest differs", result["error"])
            exchange.assert_called_once()
