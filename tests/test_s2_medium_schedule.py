import unittest

from scripts.prepare_s2 import ROOT, prepare, read
from scripts.s2_medium_schedule import partition


class ScheduleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = prepare("medium")["schedule"]
        cls.data = read(ROOT.parent / "docs/experiments/s2-medium-schedule.json")

    def test_no_reordering_or_omissions(self):
        for key, size, limit in (("fourHours", 4, 14400), ("eightHours", 9, 28800)):
            batches = partition(self.rows, size, self.data["baselineSeconds"], self.data["pairSeconds"], limit)
            self.assertEqual(batches, self.data[key])
            self.assertEqual([(b["round"], b["offset"] + i) for b in batches for i in range(b["count"])],
                             [(r["round"], r["index"]) for r in self.rows if r["round"] > 1])
            for n in range(2, 6):
                for k in ("fullFirst", "s2First"):
                    self.assertEqual(sum(b[k] for b in batches if b["round"] == n), 9)

    def test_short_timer(self):
        with self.assertRaisesRegex(ValueError, "Exceeds planning limit"):
            partition(self.rows, 9, self.data["baselineSeconds"], self.data["pairSeconds"], 14400)

    def test_missing_slot(self):
        with self.assertRaisesRegex(ValueError, "Invalid remaining round"):
            partition(self.rows[:-1], 9, self.data["baselineSeconds"], self.data["pairSeconds"], 28800)
