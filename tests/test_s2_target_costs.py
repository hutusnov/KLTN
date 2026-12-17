import unittest
from scripts.s2_target_costs import PREP, ROOT, parts, read, summarize


class TargetCosts(unittest.TestCase):
    def test_separate_controls_from_primary_and_branch(self):
        data = dict(stageSeconds={**dict.fromkeys(PREP, 1), "probeWindow": 12, "cleanup": 2,
                                  "stabilityChecks": 1, "oamAndDiff": .1})
        sample = dict(window=12, primary=3, pre=4, post=2)
        result = parts(data, sample, 22)
        self.assertEqual((result["controlPct"], result["preparation"], result["branch"]), (50, 4, 22))
        with self.assertRaises(ValueError):
            parts(data, sample, 10)
        with self.assertRaises(ValueError):
            parts(data, dict(sample, primary=9), 22)

    def test_per_pair_reduction_before_median(self):
        rows = []
        for n in (1, 2, 3):
            for app in ("teastore", "online-boutique"):
                for i, (a, b) in enumerate([(100, 1), (200, 120), (300, 150)] * 3):
                    keys = ("branch", "window", "primary", "controls")
                    rows.append(dict(round=n, case=f"{app}/{i}", full=dict.fromkeys(keys, a),
                                     s2=dict.fromkeys(keys, b)))
        self.assertTrue(all(r["medianReductionPct"]["branch"] == 50 for r in summarize(rows)))
        with self.assertRaises(ValueError):
            summarize(rows[:-1])

    def test_saved_medians_match_published_pairs(self):
        import csv
        from statistics import median
        data = read(ROOT / "s2-target-costs.json")
        self.assertEqual(len(data), 6)
        complete = read(ROOT / "s2-small-r45/target-costs-five.json")
        self.assertEqual(complete[:6], data)
        self.assertEqual(len(complete), 10)
        self.assertEqual({(r["round"], r["application"]) for r in complete},
                         {(i, a) for i in range(1, 6) for a in ("teastore", "online-boutique")})
        for record in complete:
            n = record["round"]
            source = ROOT / ("s2-small-r1/pairs.csv" if n == 1 else f"s2-small-r{23 if n <= 3 else 45}/pairs-r{n}.csv")
            with source.open(encoding="utf8") as f:
                cases = [x for x in csv.DictReader(f) if x["case"].startswith(record["application"] + "/")]
            for field, suffix in (("window", "TargetWindow"), ("branch", "Seconds")):
                expected = median(100 * (1 - float(r["s2"+suffix]) / float(r["full"+suffix])) for r in cases)
                self.assertEqual(record["medianReductionPct"][field], round(expected, 2))
