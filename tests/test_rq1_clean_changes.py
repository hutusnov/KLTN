import unittest

from scripts.rq1_clean_changes import summarize


class CleanChangesTests(unittest.TestCase):
    def setUp(self):
        self.rows = {
            ("a", case, "a", rid): {
                (scale, str(i)): (label, label)
                for scale in ("small", "medium") for i in range(1, 6)}
            for case in ("clean", "fault") for rid in ("one", "two")
            for label in ["under-permission" if (case, rid) == ("fault", "one") else "match"]
        }

    def test_false_alarms_in_faulty_change_are_not_clean_failures(self):
        self.rows["a", "fault", "a", "two"]["small", "1"] = "match", "over-permission"
        result = summarize(self.rows)
        self.assertEqual(result["counts"]["faultFalseAlerts"], 1)
        self.assertEqual(result["counts"]["cleanCasesWithAnyAlert"], 0)
        self.assertEqual(result["byTrial"]["exact"], 19)

    def test_two_alerts_one_change(self):
        for rid in ("one", "two"):
            self.rows["a", "clean", "a", rid]["medium", "5"] = "match", "under-permission"
        counts = summarize(self.rows)["counts"]
        self.assertEqual(counts["cleanFalseAlerts"], 2)
        self.assertEqual(counts["cleanTrialsWithAlert"], 1)
        self.assertEqual(counts["cleanCasesWithAnyAlert"], 1)
        self.assertEqual(counts["cleanNegativeTrials"], 20)

    def test_missing_round(self):
        self.rows["a", "clean", "a", "one"].pop(("small", "1"))
        with self.assertRaisesRegex(ValueError, "Missing scale"):
            summarize(self.rows)
