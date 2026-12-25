import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.paired_prompts import packet, grade, score, fingerprint


class PinnedPrompts(unittest.TestCase):
    def setUp(self):
        self.body = dict(messages=[dict(role="system", content="a"), dict(role="user", content="b")],
                         format={"type": "object", "required": ["policy"]}, options={}, model="local")
        self.pin = {"payload": fingerprint(self.body)}

    def test_export_only_pinned_fields(self):
        key, content = packet(self.body, self.pin)
        self.assertEqual(set(json.loads(content)), {"messages", "options", "format"})
        self.assertEqual(len(key), 64)
        self.body["messages"][1]["content"] = "changed"
        with self.assertRaisesRegex(ValueError, "Prompt"):
            packet(self.body, self.pin)

    def test_malformed_response_and_incomplete_set(self):
        key, content = packet(self.body, self.pin)
        for raw in ("", "{}", "[]", "not json"):
            self.assertFalse(score(raw, content, {}, {})["passed"])
        with TemporaryDirectory() as tmp:
            records = {key: ("one", content, {}, {})}
            folder = Path(tmp)
            with self.assertRaisesRegex(ValueError, "Response set"):
                grade(records, folder)
            (folder / (key + ".txt")).write_bytes(b"")
            result = grade(records, folder)
            self.assertFalse(result["runtimeExecuted"])
            self.assertFalse(result["providerIdentityVerified"])
            self.assertIsNone(result["cases"]["one"]["runtimeVerified"])
            self.assertFalse(result["cases"]["one"]["staticScreen"]["passed"])
            (folder / "retry.txt").touch()
            with self.assertRaisesRegex(ValueError, "Response set"):
                grade(records, folder)
