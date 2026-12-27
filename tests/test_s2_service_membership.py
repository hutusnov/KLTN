import csv
from copy import deepcopy
from pathlib import Path
import unittest

from scripts.s2_service_membership import inspect, FIELDS


class ServiceMembership(unittest.TestCase):
    def setUp(self):
        row = dict(probeUID="u", originalUID="o", sameLabelsNamespaceNode=True, readyServiceMember=False,
                   endpointSlices=[dict(slice="s", conditions=dict(ready=False, serving=False))])
        self.e = dict(sourceInventory={"app": [dict(name="p", namespace="n", uid="u")]},
                      sourceMapping=[dict(namespace="n", probeName="p", originalUID="o")],
                      identitySafetyBefore=[row], identitySafetyAfter=[deepcopy(row)])

    def test_unready_vs_absent(self):
        self.assertEqual(inspect(self.e, 1, set())["both"], 1)
        self.e["identitySafetyAfter"][0]["endpointSlices"] = []
        self.assertEqual(inspect(self.e, 1, set())["beforeOnly"], 1)
        self.e["identitySafetyBefore"][0]["endpointSlices"] = []
        self.assertEqual(inspect(self.e, 1, set())["neither"], 1)

    def test_unknown_is_not_false(self):
        row = self.e["identitySafetyAfter"][0]
        row["endpointSlices"][0]["conditions"] = {"serving": True}
        row["readyServiceMember"] = None
        result = inspect(self.e, 1, set())
        for k in ("memberNotFalse", "readyNotFalse", "servingNotFalse"):
            self.assertEqual(result[k], 1)

    def test_identity_and_coverage(self):
        for rows in ([], self.e["identitySafetyBefore"]*2,
                     [dict(self.e["identitySafetyBefore"][0], originalUID="other")]):
            with self.assertRaises(ValueError):
                inspect(dict(self.e, identitySafetyAfter=rows), 1, set())
        with self.assertRaises(ValueError):
            inspect(self.e, 1, {"u"})

    def test_report_totals(self):
        base = Path(__file__).resolve().parents[1] / "docs/experiments"
        with (base / "s2-service-membership.csv").open(encoding="utf8") as f:
            rows = list(csv.DictReader(f))
        with (base / "s2-probe-cost.csv").open(encoding="utf8") as f:
            costs = list(csv.DictReader(f))
        for profile in ("small", "medium"):
            for strategy, key in (("full-matrix", "fullPods"), ("change-aware", "s2Pods")):
                self.assertEqual(sum(int(r[key]) for r in costs if r["profile"] == profile),
                                 sum(int(r["probes"]) for r in rows
                                     if r["profile"] == profile and r["strategy"] == strategy))
        self.assertEqual([sum(int(r[k]) for r in rows) for k in FIELDS],
                         [540, 6570, 5310, 0, 0, 1260, 0, 0, 0])
