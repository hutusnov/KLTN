import unittest
from unittest.mock import patch

from scripts.audit_local_responses import compare, digest


class ResponseLink(unittest.TestCase):
    def setUp(self):
        self.raw = {"message": {"content": '{"policy":{"port":8112}}'}}
        self.args = (self.raw, b"", {}, {}, digest(self.raw))
        self.run_record = dict(afterSha256=digest({"port": 8112}), apiAccepted=True,
                               verifiedInTam=True, drift={})

    @patch("scripts.audit_local_responses.score", return_value={"passed": True})
    def test_requires_exact_verified_policy(self, screen):
        self.assertTrue(compare(*self.args, True, self.run_record)["previousRuntimeVerified"])
        for change in (dict(afterSha256="other"), dict(apiAccepted=False),
                       dict(verifiedInTam=False), dict(drift={"x": "under-permission"})):
            with self.assertRaises(ValueError):
                compare(*self.args, True, self.run_record | change)
        with self.assertRaises(ValueError):
            compare(*self.args, True, None)

    @patch("scripts.audit_local_responses.score", return_value={"passed": False})
    def test_rejected_has_no_runtime_verdict(self, screen):
        self.assertIsNone(compare(*self.args, False, None)["previousRuntimeVerified"])
        with self.assertRaises(ValueError):
            compare(*self.args, False, self.run_record)
        self.raw["message"]["content"] = "{}"
        with self.assertRaisesRegex(ValueError, "Response mismatch"):
            compare(*self.args, False, None)
