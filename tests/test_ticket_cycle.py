import csv
import json
import unittest

from scripts.ticket_cycle import ROOT, cycle


class TicketCycleTests(unittest.TestCase):
    def test_wrap_and_order(self):
        self.assertEqual(cycle(["b", "c", "a"]), {"a+b", "b+c", "c+a"})
        for invalid in ([], ["a"], ["a", "a"]):
            with self.assertRaises(ValueError):
                cycle(invalid)

    def test_cyclic_pairs_against_individual_npguard_results(self):
        docs = ROOT.parent / "docs/experiments"
        data = json.loads((docs / "ticket-cycle.json").read_bytes())
        self.assertIs(data["runtimeExecuted"], False)
        with (docs / "npguard-ticket.csv").open(encoding="utf-8-sig") as stream:
            singles = {(r["target"], r["mutation"]): json.loads(r["drift"])
                       for r in csv.DictReader(stream) if r["tam"] == "static"}
        expected = cycle({name for name, _ in singles})
        rows = data["cases"]
        self.assertEqual(len(rows), 68)
        self.assertEqual(len({r["afterSha256"] for r in rows}), 68)
        self.assertEqual({r["targets"] for r in rows}, expected)
        for row in rows:
            a, b = row["targets"].split("+")
            left, right = singles[a, "missing-rule"], singles[b, "extra-peer"]
            self.assertFalse(left.keys() & right.keys())
            self.assertEqual(row["drift"], left | right)
            self.assertFalse(row["fallback"])
            self.assertEqual(row["omitted"], sorted(row["drift"].keys() - set(row["selected"])))
            self.assertFalse(row["omitted"])
