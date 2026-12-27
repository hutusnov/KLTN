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

    def test_spread_by_case(self):
        from scripts.s2_app_medians import spread
        rows = list(spread())
        self.assertEqual([r[2:4] for r in rows], [(45, 0), (45, 0), (9, 0), (9, 0)])
        self.assertEqual([round(r[10], 2) for r in rows[:2]], [0.94, 0.72])
        self.assertTrue(all(r[10:] == (None, None) for r in rows[2:]))

    def test_changed_case(self):
        from scripts.s2_app_medians import spread

        def changed(n, medium):
            rows = reference(n, medium)
            if n == 2:
                rows[0]["case"] = rows[0]["case"].split("/")[0] + "/unknown"
            return rows

        with patch("scripts.s2_app_medians.reference", side_effect=changed):
            with self.assertRaisesRegex(ValueError, "Changed cases"):
                list(spread())
