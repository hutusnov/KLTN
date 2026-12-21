from collections import Counter, defaultdict
from tempfile import TemporaryDirectory
from pathlib import Path
import unittest

from scripts.ticket_pending import DOCS, SOURCE, SUPPORT, plan, read, write


class PendingTests(unittest.TestCase):
    def setUp(self):
        self.tam = read(SOURCE / "tam.json")
        self.evidence = read(DOCS / "ticket-coverage.json")

    def test_complete_groups_and_limits(self):
        rows = plan(self.tam, self.evidence)
        seen = {rid for t in self.evidence["trials"] for rid in t["full"]}
        targets = {r["destination"] for r in self.tam["relations"] if r["id"] not in seen}
        workloads, batches = defaultdict(set), defaultdict(set)
        for batch, rid, src, dst, *_, scope in rows:
            self.assertEqual(scope, "repeat" if rid in seen else "pending")
            workloads[batch].update([src, dst])
            batches[dst].add(batch)
        self.assertEqual(Counter(row[1] for row in rows),
                         Counter(r["id"] for r in self.tam["relations"] if r["destination"] in targets))
        self.assertTrue(all(len(b) == 1 for b in batches.values()))
        self.assertTrue(all(len(w | SUPPORT) <= 15 for w in workloads.values()))
        self.assertEqual(Counter(row[-1] for row in rows), {"pending": 189, "repeat": 12})

    def test_reproducible(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "plan.csv"
            write(out)
            self.assertEqual(out.read_text(), (DOCS / "ticket-pending.csv").read_text())
            with self.assertRaises(FileExistsError):
                write(out)

    def test_reject_partial_group(self):
        with self.assertRaisesRegex(Exception, "Incomplete group"):
            plan(self.tam, self.evidence, limit=14)

    def test_reject_stale_summary(self):
        self.evidence["summary"]["missing"].pop()
        with self.assertRaisesRegex(Exception, "Coverage differs"):
            plan(self.tam, self.evidence)

    def test_manifest_endpoints(self):
        objects = read(SOURCE / "app.json")["items"]
        deployments = {x["metadata"]["name"] for x in objects if x["kind"] == "Deployment"}
        ports = {(x["metadata"]["name"], p["port"], p.get("protocol", "TCP"))
                 for x in objects if x["kind"] == "Service" for p in x["spec"]["ports"]}
        for _, _, src, dst, port, protocol, *_ in plan(self.tam, self.evidence):
            self.assertTrue({src, dst} | SUPPORT <= deployments)
            self.assertIn((dst, port, protocol), ports)
