import csv
import unittest

from scripts.ticket_pod_inventory import DOCS, NS, final_pods


class TicketInventoryTests(unittest.TestCase):
    def test_counts_containers(self):
        self.assertEqual(final_pods(f"header\n{NS} api 2/2 Running 0"), {(NS, "api"): 2})

    def test_invalid_snapshot(self):
        for row in ("api 0/1 Running", "api 1/1 Pending", f"api 1/1 Running\n{NS} api 1/1 Running"):
            with self.assertRaises(Exception):
                final_pods(f"header\n{NS} {row}")

    def test_archived_counts(self):
        with (DOCS / "ticket-pod-inventory.csv").open(encoding="utf8") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 18)
        self.assertEqual(len({(r["case"], r["first"]) for r in rows}), 18)
        self.assertEqual(len({r["case"] for r in rows}), 10)
        for r in rows:
            self.assertEqual(r["matchingServices"], r["applicationPods"])
            self.assertEqual(r["applicationContainers"], r["applicationPods"])
            self.assertEqual((r["services"], r["helperPods"], r["systemPods"]), ("68", "3", "12"))
        self.assertEqual(sum(int(r["referenceProbePods"]) for r in rows), 189)
        self.assertEqual(sum(int(r["selectedProbePods"]) for r in rows), 103)
