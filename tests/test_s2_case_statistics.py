import unittest
from scripts.s2_case_statistics import APPS, CASES, cluster, distribution, sample


def batch(n):
    rows = [dict(key=a + "/" + c, full=100, selected=10 + i + n, first="full-matrix",
                 reject=c != "equivalent-peer") for a in APPS for i, c in enumerate(CASES)]
    return n, rows, 0


class S2CaseStatistics(unittest.TestCase):
    def test_keeps_repeated_pairs_together(self):
        groups = cluster([batch(1), batch(2)], 2)
        rows = sample(groups, [(APPS[0], CASES[0])] * 2)
        self.assertEqual([r["selected"] for r in rows], [11, 12, 11, 12])

    def test_missing_and_duplicate(self):
        for data in ([batch(1)], [batch(1), batch(1)], [batch(1), batch(3)]):
            with self.assertRaises(ValueError):
                cluster(data, 2)

    def test_one_round_is_descriptive(self):
        result = distribution(cluster([batch(1)], 1), APPS[:1], False)
        self.assertIsNone(result["savingPct"]["bootstrap95"])
        self.assertEqual(result["secondsSaved"]["median"], 85)

    def test_repeatable(self):
        groups = cluster([batch(1), batch(2)], 2)
        result = distribution(groups, APPS, True)
        self.assertEqual(result, distribution(groups, APPS, True))
        self.assertEqual((result["pairs"], result["cases"]), (36, 18))
        self.assertEqual(result["savingPct"]["median"], 84.5)
        low, high = result["savingPct"]["bootstrap95"]
        self.assertLess(low, 84.5)
        self.assertGreater(high, 84.5)
