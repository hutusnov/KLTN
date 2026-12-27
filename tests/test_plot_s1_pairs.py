import csv
from statistics import median
import unittest

from scripts.plot_s1_pairs import SOURCE, groups


class PairPlotTests(unittest.TestCase):
    def setUp(self):
        with SOURCE.open(encoding='utf-8-sig', newline='') as f:
            self.rows = list(csv.DictReader(f))

    def test_disjoint_ranges(self):
        for scale, expected in [('small', 23.71), ('medium', 31.73)]:
            data = groups(self.rows, scale)
            a, b = data['teastore'], data['online-boutique']
            self.assertTrue(0 < min(a) <= max(a) < expected < min(b))
            self.assertEqual(round(median(a + b), 2), expected)

    def test_bad_pairs(self):
        row = self.rows[0]
        for rows in [self.rows[1:], self.rows + [row],
                     [dict(row, reductionPct='0')] + self.rows[1:]]:
            with self.assertRaises(ValueError):
                groups(rows, row['profile'])
