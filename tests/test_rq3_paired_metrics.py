import unittest
from scripts.rq3_paired_metrics import classify


class PairedMetricsTests(unittest.TestCase):
    def setUp(self):
        self.row = dict(before={"a": "under-permission"}, after={},
                        diagnosticBefore={"b": "under-permission"},
                        diagnosticAfter={"b": "under-permission"}, outcome=dict(completeEvidence=True))

    def test_persistent_not_new(self):
        result = classify(self.row)
        self.assertTrue(result["verifiedInTam"])
        self.assertFalse(result["allMeasuredRestored"])
        self.assertEqual(result["persistentOutsideTam"], ["b"])
        self.assertEqual(result["newOutsideTam"], [])

    def test_fix_with_new_drift(self):
        self.row["after"]["c"] = "over-permission"
        self.row["diagnosticAfter"]["b"] = "over-permission"
        result = classify(self.row)
        self.assertTrue(result["targetsRestored"])
        self.assertFalse(result["verifiedInTam"])
        self.assertEqual(result["newInTam"], ["c"])
        self.assertEqual(result["newOutsideTam"], ["b"])

    def test_incomplete(self):
        self.row["outcome"]["completeEvidence"] = False
        with self.assertRaises(ValueError):
            classify(self.row)
