import csv
import unittest
from collections import Counter

from scripts.scale_setup_costs import ROOT, baseline, positive, read


class SetupCosts(unittest.TestCase):
    def test_parallel_measurements_are_not_summed(self):
        docs = {"base/codes.json": [0, 0], "base/elapsed.json": {"wallSeconds": 10},
                "base/teastore.time.json": {"elapsed": 9, "exit": 0},
                "base/online-boutique.time.json": {"elapsed": 7, "exit": 0}}
        self.assertEqual(baseline(docs.__getitem__, "base"), 10)
        docs["base/online-boutique.time.json"]["elapsed"] = 11
        with self.assertRaises(ValueError):
            baseline(docs.__getitem__, "base")
        for value in (True, 0, -1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                positive(value)

    def test_one_record_per_accepted_block(self):
        with (ROOT / "pairs.csv").open(encoding="utf8") as stream:
            counts = Counter((r["profile"], r["block"]) for r in csv.DictReader(stream))
        rows = read(ROOT.parent / "s1-setup.json")
        self.assertEqual(len(rows), len(counts))
        for row in rows:
            self.assertEqual(row["acceptedPairs"], counts.pop((row["profile"], row["block"])))
            self.assertEqual(len(row["baselineSeconds"]), 3)
            self.assertEqual(row["threeBaselineSeconds"], sum(row["baselineSeconds"]))
            self.assertEqual(row["deployments"], 25)
        self.assertFalse(counts)
