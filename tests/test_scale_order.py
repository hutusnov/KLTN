import unittest

from scripts.report_scale_order import compare


class OrderSensitivity(unittest.TestCase):
    def rows(self):
        methods = ["full-matrix", "change-aware"]
        return [
            {
                "round": n,
                "profile": "medium",
                "application": app,
                "case": str(i),
                "order": methods if n == 1 else methods[::-1],
                "reductionPct": v,
            }
            for n, v in [(1, 30), (2, 20)]
            for app in ["teastore", "online-boutique"]
            for i in range(9)
        ]

    def test_partial_round_cannot_supply_the_other_order(self):
        self.assertEqual(list(compare(self.rows()[:-1])), [])

    def test_pairing_by_case_and_direction(self):
        rows = self.rows()
        rows[18]["order"] = rows[0]["order"]
        result = list(compare(rows))
        self.assertEqual(result[0][3:], (8, 30, 20, 10))
        self.assertEqual(result[1][3:], (9, 30, 20, 10))

    def test_duplicate_case_is_rejected(self):
        rows = self.rows()
        rows[0]["case"] = rows[1]["case"]
        with self.assertRaises(ValueError):
            list(compare(rows))
