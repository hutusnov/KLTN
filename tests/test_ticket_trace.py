import json
import shutil
import unittest
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.ticket_trace import ROOT, trace


class TicketTraceTests(unittest.TestCase):
    def test_frozen_candidate(self):
        rows = trace()
        self.assertEqual(Counter(r["basis"] for r in rows),
                         {"url": 128, "mongodb": 18, "mongodb-default": 2, "outsider-control": 68})
        self.assertEqual(sum(r["references"] for r in rows), 253)
        ids = {r["id"]: r for r in rows}
        self.assertEqual(len(ids), 216)
        self.assertIn("nginx.conf#L343", ids["r110"]["links"])
        self.assertEqual(ids["r150"]["links"], "")

    def test_stale_evidence(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "train-ticket"
            shutil.copytree(ROOT, root)
            path = root / "generated/connectivity.json"
            data = json.loads(path.read_bytes())
            data["connections"][0]["evidence"][0]["line"] += 1
            path.write_text(json.dumps(data), encoding="utf8")
            with self.assertRaisesRegex(ValueError, "connectivity.json"):
                trace(root)
            (root / "upstream/ts-ui-dashboard/nginx.conf").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "nginx.conf"):
                trace(root)
