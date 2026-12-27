import csv
import json
import unittest
from xml.etree import ElementTree

from scripts.ec2_case_statistics import APPS, ROOT, clusters, costs, draws, generate, percentile
from scripts.ec2_distribution import chart


class PairedStatisticsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (ROOT / "pairs.csv").open(encoding="utf8") as f:
            cls.rows = list(csv.DictReader(f))

    def test_grouping_and_resampling(self):
        groups = clusters(self.rows)
        self.assertEqual(len(groups), 18)
        self.assertTrue(all(len(g) == 10 for g in groups.values()))
        samples = list(draws())
        self.assertEqual(len(samples), 2000)
        self.assertTrue(any(len(set(d["teastore"])) < 9 for d in samples))
        for app in APPS:
            self.assertTrue(all(len(d[app]) == 9 and all(a == app for a, _ in d[app]) for d in samples))
        with self.assertRaises(ValueError):
            clusters(self.rows[1:] + [self.rows[1]])
        with self.assertRaises(ValueError):
            costs(dict(self.rows[0], change_seconds="nan"))

    def test_regenerate_and_reconcile(self):
        self.assertEqual(percentile([1, 2, 3, 4], .25), 1.75)
        out = generate()
        self.assertEqual(out, json.loads((ROOT.parent / "ec2-case-statistics.json").read_bytes()))
        for p in out["profiles"].values():
            self.assertEqual(p["all"]["change"]["untested"], 2160)
            self.assertEqual(p["all"]["full"]["tp"], 80)
            self.assertLess(p["teastore"]["metrics"]["timeReductionPct"]["max"],
                            p["online-boutique"]["metrics"]["timeReductionPct"]["min"])
            for group in p.values():
                for method in ("full", "change"):
                    for key, value in group[method].items():
                        self.assertEqual(value, sum(c[method][key] for c in group["byMutation"].values()))

    def test_all_pairs_drawn(self):
        svg = chart(self.rows)
        self.assertEqual((ROOT.parent / "ec2-distribution.svg").read_text(encoding="utf8"), svg)
        self.assertEqual(len(ElementTree.fromstring(svg).findall(".//{*}circle")), 180)
