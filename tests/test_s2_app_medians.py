import unittest
from unittest.mock import patch

from scripts.s2_app_medians import summarize
from scripts.s2_shared_costs import reference


class AppMedians(unittest.TestCase):
    def test_published_rounds(self):
        rows = list(summarize())
        self.assertEqual(len(rows), 12)
        for app, low, high, medium in (("teastore", 76.00, 76.20, 80.22),
                                       ("online-boutique", 82.48, 82.86, 93.87)):
            small = [round(r[-1], 2) for r in rows if r[2] == app and r[0] == "small"]
            self.assertEqual((len(small), min(small), max(small)), (5, low, high))
            self.assertEqual([round(r[-1], 2) for r in rows if r[2] == app and r[0] == "medium"], [medium])

    def test_reject_inconsistent_rate(self):
        rows = reference(1, False)
        rows[0]["reductionPct"] = "0"
        with patch("scripts.s2_app_medians.reference", return_value=rows):
            with self.assertRaises(ValueError):
                list(summarize())
