from copy import deepcopy
from unittest import TestCase
from scripts.ledger_partial import prepare, FAULTS
from scripts.large_reduced import subset, progress, block_plan
from scripts.run_ledger import ROOT, read


class ReducedChecks(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = block_plan("large")
        cls.data = read(ROOT/"docs/experiments/large25-summary.json")

    def test_progress(self):
        report = progress(self.plan, self.data)
        self.assertEqual(len(report["missing"]), 10)
        self.assertFalse(report["originalComplete"] or report["reducedComplete"])
        for field, value in (("key","wrong"), ("order",[]), ("index", 13)):
            bad = deepcopy(self.data)
            bad["pairs"][0][field] = value
            with self.assertRaises(ValueError):
                progress(self.plan, bad)

    def test_repeated_or_unbalanced(self):
        bad = deepcopy(self.data)
        bad["pairs"].append(bad["pairs"][0])
        with self.assertRaises(ValueError):
            progress(self.plan, bad)
        rows = deepcopy(self.plan["schedule"])
        rows[0]["order"].reverse()
        with self.assertRaises(ValueError):
            subset(dict(self.plan, schedule=rows))

    def test_two_ingress_edits(self):
        files, seq = prepare()
        self.assertEqual([len(s["plan"]["selectedRelations"]) for s in seq], [12,12,12,12,6,6,12])
        for s in seq[2:-1]:
            self.assertEqual(s["snapshot"], "after")
        sets = [{r["relationId"] for r in s["plan"]["selectedRelations"]} for s in seq[4:6]]
        self.assertFalse(sets[0] & sets[1])
        self.assertEqual([len(ids & FAULTS.keys()) for ids in sets], [1,1])
