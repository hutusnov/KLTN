import unittest

from scripts.ticket_scale_times import RUNTIME, breakdown


class ScaleTimingTests(unittest.TestCase):
    def setUp(self):
        self.ev = dict(stageSeconds=dict.fromkeys(RUNTIME, 1.0), totalDurationSeconds=7, durationSeconds=0.99)
        self.ev["stageSeconds"]["oamAndDiff"] = 0.5

    def test_inner_probe_and_diff_are_not_counted_twice(self):
        row = breakdown(8, self.ev)
        self.assertEqual(row["residual"], 0.5)
        self.assertEqual(row["probing"], 1)
        self.assertEqual(row["checksAndDiff"], 1.5)

    def test_wrong_totals(self):
        for key, value in (("totalDurationSeconds", 7.5), ("durationSeconds", 1.1)):
            with self.assertRaises(ValueError):
                breakdown(8, {**self.ev, key: value})
        with self.assertRaises(ValueError):
            breakdown(7.1, self.ev)

    def test_stage_schema(self):
        for key, value in (("extra", 0), ("cleanup", -1), ("probeWindow", float("nan"))):
            stages = {**self.ev["stageSeconds"], key: value}
            with self.assertRaises(ValueError):
                breakdown(8, {**self.ev, "stageSeconds": stages})
