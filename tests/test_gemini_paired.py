import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from scripts.gemini_paired import encode, run, schema


class GeminiTest(unittest.TestCase):
    def setUp(self):
        packet = dict(messages=[dict(role="system", content="a"), dict(role="user", content="b")],
                      options=dict(temperature=0, seed=42, num_predict=2048), format={"type": "object"})
        self.records = {str(i): (str(i), encode(packet), {}, {}) for i in range(4)}

    def test_nested_labels(self):
        self.assertEqual(schema({"additionalProperties": {"type": "string", "maxLength": 63}}),
                         {"additionalProperties": {"type": "string"}})

    def test_constants(self):
        self.assertEqual(schema({"const": ["Ingress"]})["items"]["enum"], ["Ingress"])
        self.assertEqual(schema({"const": {"name": "n"}})["properties"]["name"]["enum"], ["n"])

    @patch("scripts.gemini_paired.generate")
    def test_dry_run(self, generate):
        with TemporaryDirectory() as d:
            path = Path(d) / "batch"
            run(self.records, path)
            self.assertEqual(len(list(path.glob("*.request.json"))), 4)
            generate.assert_not_called()
            with self.assertRaises(FileExistsError):
                run(self.records, path)

    @patch.dict(os.environ, GEMINI_API_KEY="unit-test-key")
    @patch("scripts.gemini_paired.generate", side_effect=ValueError("429"))
    def test_limit_stops_without_retry(self, generate):
        with TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError, "429"):
                run(self.records, Path(d) / "batch", True)
            generate.assert_called_once()

    @patch.dict(os.environ, GEMINI_API_KEY="unit-test-key")
    @patch("scripts.gemini_paired.generate", return_value={"candidates": [{"finishReason": "MAX_TOKENS"}]})
    def test_incomplete_never_verified(self, generate):
        with TemporaryDirectory() as d:
            path = Path(d) / "batch"
            run(self.records, path, True)
            self.assertEqual(generate.call_count, 4)
            report = json.loads((path / "screen.json").read_bytes())
            self.assertTrue(all(not r["staticScreen"]["passed"] and r["runtimeVerified"] is None
                                for r in report["cases"].values()))
            for f in path.rglob("*"):
                if f.is_file():
                    self.assertNotIn(b"unit-test-key", f.read_bytes())
