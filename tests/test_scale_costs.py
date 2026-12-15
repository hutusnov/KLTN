import unittest

from scripts.report_scale_costs import matched, costs


class TestMatchedCosts(unittest.TestCase):
    def setUp(self):
        self.rows = [
            dict(profile=p, round=n, application=a, case=str(i))
            for p in ("small", "medium")
            for n in range(1, 6)
            for a in ("teastore", "online-boutique")
            for i in range(9)
        ]

    def test_partial_round_excluded_from_both_profiles(self):
        rounds, profiles = matched(self.rows[:-8])
        self.assertEqual(rounds, [1, 2, 3, 4])
        self.assertEqual([len(g) for g in profiles.values()], [72, 72])
        self.assertEqual(matched(self.rows)[0], [1, 2, 3, 4, 5])

    def test_changed_and_duplicate_cases(self):
        for replacement in [self.rows[-2], dict(self.rows[-1], case="new")]:
            with self.assertRaises(ValueError):
                matched(self.rows[:-1] + [replacement])

    def test_weighted_and_median_are_distinct(self):
        rows = [dict(full=dict(x=a), change=dict(x=b)) for a,b in [(2,3),(8,4)]]
        self.assertEqual(costs(rows, "x")[:3], (5, 3.5, 0))
        self.assertAlmostEqual(costs(rows, "x")[3], 30)
        self.assertEqual(costs(rows, "x")[4], 1)

    def test_invalid_cost(self):
        for a,b in [(0, 1), (1, -1), (1, float("nan"))]:
            with self.assertRaises(ValueError):
                costs([dict(full=dict(x=a), change=dict(x=b))], "x")
