import unittest

from scripts.s2_confirmation_pairs import report


class ConfirmationPairs(unittest.TestCase):
    def test_confirmation_only_after_no_alert(self):
        result = report([dict(full=100, selected=10, reject=True),
                         dict(full=20, selected=5, reject=False)])
        self.assertEqual(result["measuredScreen"]["medianPairSavingPct"], 82.5)
        self.assertEqual(result["modeledConfirmation"], dict(
            medianPairSavingPct=32.5, totalSavingPct=70.83, totalSeconds=35, slowerPairs=1))

    def test_control_has_negative_saving(self):
        result = report([dict(full=80, selected=20, reject=False)])
        self.assertEqual(result["modeledConfirmation"]["medianPairSavingPct"], -25)

    def test_invalid_time(self):
        for seconds in (0, -1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                report([dict(full=seconds, selected=1, reject=True)])
