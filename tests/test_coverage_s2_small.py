import unittest

from scripts.coverage_s2_small import describe


class CoverageTests(unittest.TestCase):
    def test_repeated_selection_and_omitted_drift(self):
        pair = dict(untested=['b'], referenceDrift={'b': 'over-permission'}, selectedDrift={})
        result = describe({'a', 'b'}, [pair, pair])
        self.assertEqual(result['caseRelations'], 4)
        self.assertEqual(result['measured'], 2)
        self.assertEqual(result['untested'], 2)
        self.assertEqual(result['distinctMeasured'], 1)
        self.assertEqual(result['distinctNeverSelected'], 1)
        self.assertEqual(result['omittedDrifts'], {'b': 2})

    def test_drift_cannot_be_observed_on_skipped_relation(self):
        pair = dict(untested=['b'], referenceDrift={}, selectedDrift={'b': 'under-permission'})
        with self.assertRaises(ValueError):
            describe({'a', 'b'}, [pair])
