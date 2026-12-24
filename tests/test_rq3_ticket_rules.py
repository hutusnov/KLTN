import unittest
from collections import Counter
from scripts.rq3_ticket_rules import DOCS, read, target


class TicketRules(unittest.TestCase):
    def test_multiple_edits_rejected(self):
        policy = dict(kind="NetworkPolicy", metadata=dict(namespace="demo", name="one"))
        other = dict(kind="NetworkPolicy", metadata=dict(namespace="demo", name="two"))
        self.assertEqual(target([policy], [dict(policy, spec={})]), "NetworkPolicy/demo/one")
        with self.assertRaises(ValueError):
            target([], [policy, other])
        with self.assertRaises(ValueError):
            target([], [policy, policy])

    def test_archive_counts(self):
        report = read(DOCS / "rq3-ticket-rules.json")
        self.assertFalse(report["runtimeExecuted"] or report["evaluationEligible"])
        rows = report["trials"]
        self.assertEqual(Counter(r["status"] for r in rows),
                         {"proposed": 10, "control": 4, "unsupported-nonempty-group": 2})
        unique = {}
        for r, old in zip(rows, read(DOCS / "ticket-coverage.json")["trials"], strict=True):
            self.assertEqual((r["case"], r["observed"]), (old["case"], old["drift"]))
            result = (r["status"], r.get("candidateSha256"))
            self.assertEqual(unique.setdefault(r["case"], result), result)
            if r["status"] == "proposed":
                self.assertEqual(r["predictedAfter"], {})
                self.assertFalse(r["otherDifferences"])
                for d in r["remainingDifferences"]:
                    self.assertTrue(d["baseline"])
                    self.assertIsNone(d["patched"])
        self.assertEqual(len(unique), 9)
