import hashlib
import unittest
from urllib.request import Request

from scripts.ticket_layers import PublicRedirect, totals, verify


class LayerAuditTests(unittest.TestCase):
    def test_shared_layer_counted_once(self):
        row = dict(image="test", platform="linux/amd64", layers=[("a", 42), ("b", 63)])
        result = totals([row, dict(row, layers=[("a", 42)])])
        self.assertEqual(result["distinctLayers"], 2)
        self.assertEqual(result["summedBytes"], 147)
        self.assertEqual(result["uniqueBytes"], 105)
        for bad in (dict(row, platform="linux/arm64"), dict(row, layers=[("a", 40)])):
            with self.assertRaises(ValueError):
                totals([row, bad])

    def test_changed_content(self):
        sha = "sha256:" + hashlib.sha256(b"{}").hexdigest()
        self.assertEqual(verify(b"{}", sha), {})
        with self.assertRaises(ValueError):
            verify(b"[]", sha)

    def test_redirect_drops_auth(self):
        req = Request("https://example.org", headers={"Authorization": "Bearer dummy"})
        callback = PublicRedirect().redirect_request
        dest = callback(req, None, 307, "", {}, "https://example.net")
        self.assertNotIn("Authorization", dict(dest.header_items()))
        with self.assertRaises(ValueError):
            callback(req, None, 307, "", {}, "http://example.net")
