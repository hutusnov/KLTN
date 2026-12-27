import csv
import unittest

from scripts.s2_joint import ROOT, audit


class JointChanges(unittest.TestCase):
    def test_both_scales_match_published_selection(self):
        with (ROOT.parent / "docs/experiments/s2-joint.csv").open(encoding="utf8", newline="") as f:
            rows = list(csv.reader(f))[1:]
        self.assertEqual(len(rows), 162)
        self.assertEqual(len({tuple(r[:3]) for r in rows}), 162)
        self.assertEqual(sum(int(r[3]) for r in rows), 144)
        self.assertTrue(all(r[4] == "2" and r[6:] == ["", "", ""] for r in rows))
        for profile in ("medium", "small"):
            with self.subTest(profile=profile):
                self.assertEqual([list(map(str, r)) for r in audit(profile)], rows)
