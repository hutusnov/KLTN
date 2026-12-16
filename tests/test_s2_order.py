import unittest
from scripts.summarize_s2 import order_diagnostic, FULL, S2


def row(n, first, reduction, key="a"):
    return dict(key=key, round=n, order=[first, S2 if first == FULL else FULL],
                timeReductionPct=reduction)


class OrderTests(unittest.TestCase):
    def test_no_comparison_across_cases_or_nonpaired_rounds(self):
        data = order_diagnostic([row(1, FULL, 20), row(2, S2, 10, "b"), row(3, FULL, 30)])
        self.assertEqual(len(data["unmatched"]), 3)
        self.assertIsNone(data["medianDifferencePp"])

    def test_sign_is_independent_of_round_order_and_fifth_is_separate(self):
        data = order_diagnostic([row(2, S2, 70), row(1, FULL, 60), row(3, S2, 25),
                                 row(4, FULL, 40), row(5, S2, 15)])
        self.assertEqual(data["medianDifferencePp"], -2.5)
        self.assertEqual(data["unmatched"], [{"case": "a", "round": 5}])
        self.assertEqual(data["observations"], 5)

    def test_duplicate_and_same_order_rejected(self):
        for n in (1, 2):
            with self.assertRaises(ValueError):
                order_diagnostic([row(1, FULL, 11), row(n, FULL, 10)])
