import unittest

from scripts.summarize_paired_experiment import distribution


class PairedDistributionTests(unittest.TestCase):
    def test_inclusive_quartiles_have_documented_interpolation(self):
        result = distribution([4, 1, 3, 2])
        self.assertEqual(result['count'], 4)
        self.assertEqual(result['median'], 2.5)
        self.assertEqual(result['q1'], 1.75)
        self.assertEqual(result['q3'], 3.25)
        self.assertEqual(result['iqr'], 1.5)
        self.assertFalse(result['inferentialClaim'])

    def test_missing_data_is_not_zero_and_single_sample_has_no_iqr(self):
        self.assertIsNone(distribution([])['median'])
        self.assertEqual(distribution([])['count'], 0)
        self.assertEqual(distribution([-1])['median'], -1)
        self.assertIsNone(distribution([-1])['iqr'])

    def test_rejects_nonfinite_and_boolean_observations(self):
        for value in [float('nan'), float('inf'), True, '1']:
            with self.subTest(value=value), self.assertRaises(ValueError):
                distribution([value])
