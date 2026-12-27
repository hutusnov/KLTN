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

    def test_both_can_miss_and_unmeasured_negatives_are_not_tn(self):
        from scripts.coverage_s2_small import diagnostic
        truth = dict(a="under-permission", b="match", c="match")
        pair = dict(referenceDrift={}, selectedDrift={}, untested=["a", "b"])
        result = diagnostic(truth, pair)
        self.assertEqual(result["missedByBoth"], ["a"])
        self.assertEqual(result["skippedPositives"], ["a"])
        self.assertEqual(result["full"]["tn"], 2)
        self.assertEqual(result["selected"]["tn"], 1)
        self.assertEqual(result["selected"]["fn"], 1)
        self.assertEqual(result["selected"]["untested"], 2)

    def test_wrong_direction_is_not_a_shared_omission(self):
        from scripts.coverage_s2_small import diagnostic
        wrong = dict(a="over-permission")
        pair = dict(referenceDrift=wrong, selectedDrift=wrong, untested=[])
        result = diagnostic(dict(a="under-permission"), pair)
        self.assertEqual(result["missedByBoth"], [])
        for key in ("full", "selected"):
            self.assertEqual(result[key]["wrongDirection"], 1)
