from unittest import TestCase

from scripts.ticket_confirmation_mix import analyze, DOCS, read


class ConfirmationMixTests(TestCase):
    def setUp(self):
        self.data = read(DOCS / "ticket-confirmation-orders.json")

    def test_reproduce_measured_mix(self):
        actual = analyze(self.data)
        self.assertEqual(actual, read(DOCS / "ticket-confirmation-mix.json"))
        avg = actual["equalOrderWeights"]
        self.assertAlmostEqual(avg["seconds"]["netAtObservedMix"], -4, places=3)
        self.assertAlmostEqual(avg["attempts"]["netAtObservedMix"] * 6, 16)
        for row in avg.values():
            p = row["equalControlBreakEvenPct"] / 100
            self.assertAlmostEqual(p * row["faultSaving"], (1-p) * sum(row["controlPenalty"].values()) / 2)

    def test_reject_missing_confirmation(self):
        self.data["selectedFirst"]["cases"]["price-equivalent"]["decision"]["confirmed"] = False
        with self.assertRaisesRegex(ValueError, "decision"):
            analyze(self.data)

    def test_reject_inconsistent_totals(self):
        self.data["totals"]["gateSeconds"] += 1
        with self.assertRaisesRegex(ValueError, "Totals"):
            analyze(self.data)
