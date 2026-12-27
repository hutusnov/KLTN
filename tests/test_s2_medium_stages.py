import csv
from pathlib import Path
import unittest


class MediumStageEvidence(unittest.TestCase):
    def test_round_one_matches_published_pairs(self):
        base = Path(__file__).resolve().parents[1] / "docs/experiments"

        def rows(name):
            with (base / name).open(encoding="utf8") as stream:
                return list(csv.DictReader(stream))

        stages = rows("s2-medium-stages.csv")
        matched = rows("s2-matched-r1.csv")
        self.assertEqual([int(r["index"]) for r in stages], list(range(18)))
        self.assertEqual([r["index"] for r in stages if r["referenceDrifts"] == "0"], ["10", "17"])
        self.assertEqual(sum(int(r["s2_targetSamples"]) for r in stages), 432)
        for r, ref in zip(stages, matched, strict=True):
            for field in ("case", "index", "first"):
                self.assertEqual(r[field], ref[field])
            self.assertEqual(r["block"], ref["mediumBlock"])
            self.assertEqual(r["sameDrifts"], "True")
            for method in ("full", "s2"):
                branch = float(r[method + "_branchSeconds"])
                self.assertEqual(branch, float(ref["medium" + method.capitalize() + "Seconds"]))
                window = float(r[method + "_windowSeconds"])
                self.assertLessEqual(window, branch)
                durations = [float(r[method + "_" + k + "Seconds"]) for k in ("primary", "controls")]
                self.assertGreater(min(durations), 0)
                self.assertLessEqual(sum(durations), window + .01)
