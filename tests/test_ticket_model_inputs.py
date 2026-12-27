import unittest
from unittest.mock import patch

from scripts import ticket_model_inputs as subject


class TicketChecks(unittest.TestCase):
    def assess(self, result, initial=("r1",)):
        with patch.object(subject, "modeled_drift", return_value=list(initial)), patch.object(
            subject, "screen", return_value=result
        ):
            return subject.assess(({}, {}, {}, "r1"), {}, {})

    def test_wrong_observation(self):
        with self.assertRaisesRegex(ValueError, "initial"):
            self.assess({}, ("r2",))

    def test_block_incomplete_or_rejected(self):
        for result in [{"stage": "prepared"}, {"stage": "rejected", "modeledDrift": []}]:
            self.assertFalse(self.assess(result)["eligibleForLab"])

    def test_separate_new_and_retained(self):
        row = self.assess(dict(stage="prepared", modeledDrift=["r1", "r2"]))
        self.assertTrue(row["unresolved"])
        self.assertEqual(row["newAlerts"], ["r2"])
        self.assertFalse(row["eligibleForLab"])

    def test_requires_verification(self):
        row = self.assess(dict(stage="prepared", modeledDrift=[]))
        self.assertTrue(row["eligibleForLab"])
        self.assertFalse(row["runtimeVerified"])
        self.assertTrue(row["humanReviewRequired"])

    def test_recorded_controls(self):
        cases = subject.read(subject.DOCS / "ticket-model-checks.json")["cases"]
        controls = subject.read(subject.DOCS / "ticket-negative-controls.json")["cases"]
        self.assertEqual([c["case"] for c in cases], list(subject.CASES))
        for row, control in zip(cases, controls, strict=True):
            self.assertEqual(row["case"], control["case"])
            self.assertTrue(row["rule"]["eligibleForLab"])
            negative = row["emptyIngress"]
            self.assertFalse(negative["eligibleForLab"])
            self.assertEqual(sorted(control["alerts"]), negative["modeledDrift"])
