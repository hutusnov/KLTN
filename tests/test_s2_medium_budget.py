import unittest

from scripts.s2_medium_budget import capacity


class BudgetTests(unittest.TestCase):
    def test_reserve_and_boundary(self):
        data = [900.1] * 3, [1946.1] * 6
        first = capacity(14400, *data, 12)
        self.assertEqual(first["count"], 4)
        limit = first["baselineSeconds"] + first["pairSeconds"] + 900
        self.assertEqual(capacity(limit, *data, 12)["count"], 1)
        self.assertEqual(capacity(limit - 1, *data, 12)["count"], 0)
        self.assertEqual(capacity(14400, *data, 2)["count"], 2)

    def test_bad_duration(self):
        for v in (0, float("nan"), float("inf"), -1):
            with self.assertRaises(ValueError):
                capacity(14400, [v] * 3, [900] * 6, 18)
