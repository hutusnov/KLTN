import unittest
from collections import Counter
from scripts.extended_kind_schedule import load, schedule


class KindScheduleTests(unittest.TestCase):
    def setUp(self):
        self.pilot = load("rq2-pilot.csv")
        self.evidence = load("s2-extended-evidence.csv")

    def test_phases(self):
        rows = schedule(self.pilot, self.evidence)
        self.assertEqual(Counter(r["phase"] for r in rows),
                         {"new-target": 14, "other-direction": 15, "control": 17, "archived": 2})
        self.assertEqual({k for r in rows[:14] for k in r["planned"].split()},
                         {r["relation"] for r in self.evidence if r["kindMissingRule"] == "outside-two-trials"})
        self.assertEqual(len({k for r in rows[:29] for k in r["predicted"].split()}), 39)
        self.assertTrue(all(not r["predicted"] for r in rows[29:46]))

    def test_no_dropped_controls(self):
        with self.assertRaises(ValueError):
            schedule([r for r in self.pilot if r["modeledDrift"]], self.evidence)

    def test_prior_match_cannot_replace_missing_rule_drift(self):
        next(r for r in self.evidence if r["relation"] == "teastore/r008")["kindMissingRule"] = "match"
        with self.assertRaisesRegex(ValueError, "Prior trial differs"):
            schedule(self.pilot, self.evidence)
