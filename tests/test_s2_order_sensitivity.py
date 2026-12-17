import unittest

from scripts.s2_order_sensitivity import FULL, S2, contrasts, read_round


class OrderSensitivityTests(unittest.TestCase):
    def test_direction_and_medians(self):
        rows = [(FULL, 70), (S2, 71), (FULL, 75), (S2, 73), (FULL, 98)]
        self.assertEqual(list(contrasts([{"a": row} for row in rows])), [("a", 3)])

    def test_missing_case(self):
        with self.assertRaises(ValueError):
            list(contrasts([{"a": (FULL, 70)}, {}]))

    def test_published_rounds(self):
        rounds = [read_round(n) for n in range(1, 6)]
        for sample in (rounds, rounds[:2] + rounds[3:]):
            result = list(contrasts(sample))
            self.assertEqual(len(result), 18)
            self.assertLess(max(abs(v) for _, v in result), 0.382)
