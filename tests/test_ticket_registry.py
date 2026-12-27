import unittest
from unittest.mock import patch
from email.message import Message
from io import BytesIO

from scripts.ticket_registry import ACCEPT, ROOT, images, inspect, read


class RegistryTests(unittest.TestCase):
    def test_archived_responses(self):
        folder = ROOT.parent / "docs/experiments"
        rows = read(folder / "ticket-registry.json")["rows"]
        retries = read(folder / "ticket-registry-retry.json")["rows"]
        self.assertEqual([x["image"] for x in rows], images())
        self.assertEqual([x["image"] for x in retries], [x["image"] for x in rows if not x["confirmed"]])
        locked = read(ROOT / "applications/train-ticket/image-lock.json")["images"]
        self.assertEqual(set(locked.values()), {x for x in images() if not x.startswith("python:")})
        final = {r["image"]: r for r in rows + retries}
        self.assertEqual(len(final), 47)
        for image, r in final.items():
            self.assertTrue(r["confirmed"])
            self.assertEqual(r["status"], 200)
            self.assertEqual(r["digest"], image.split("@")[1])
            self.assertIn(r["media"], ACCEPT.split(", "))

    @patch("scripts.ticket_registry.urlopen")
    def test_wrong_digest_is_rejected(self, http):
        reply = BytesIO()
        reply.status = 200
        reply.headers = Message()
        reply.headers["Content-Type"] = ACCEPT.split(", ")[0]
        reply.headers["Docker-Content-Digest"] = "sha256:" + "0" * 64
        http.side_effect = [BytesIO(b'{"token":"dummy"}'), reply]
        result = inspect(images()[0])
        self.assertFalse(result["confirmed"])
        self.assertNotIn("dummy", str(result))
        self.assertEqual(http.call_args.args[0].method, "HEAD")
