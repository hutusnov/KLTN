from copy import deepcopy
import unittest

from netpolguard.probe_planner.relation_pilot import plan_relations
from scripts.score_single_node import read
from scripts.single_node_scale import ROOT, load


class RelationPilot(unittest.TestCase):
    def setUp(self):
        app, self.tam, _ = load("teastore", 2)
        self.app = app["items"]
        self.p = read(ROOT/"extended-candidates-v2/teastore/baseline.json")["items"][0]
        self.all = {r["id"] for r in self.tam["relations"]}

    def plan(self, old, new):
        return plan_relations(self.tam, self.app+old, self.app+new, self.tam)

    def test_creation_deletion_and_empty(self):
        for a,b in [([], [self.p]), ([self.p], [])]:
            self.assertEqual(self.plan(a,b)["selected"], ["r010","r015"])
        result = self.plan([],[])
        self.assertEqual(result["selected"], [])
        self.assertEqual(result["ciVerdict"], "not-evaluated")
        self.assertEqual(set(result["untested"]), self.all)

    def test_direction_change_keeps_old_and_new(self):
        p = deepcopy(self.p)
        p["spec"].pop("ingress")
        p["spec"]["policyTypes"] = ["Egress"]
        outgoing = {r["id"] for r in self.tam["relations"] if r["source"] == "teastore-auth"}
        self.assertTrue(outgoing)
        self.assertEqual(set(self.plan([], [p])["selected"]), outgoing)
        self.assertEqual(set(self.plan([self.p], [p])["selected"]), outgoing | {"r010","r015"})

    def test_wildcard_and_namespace(self):
        p = deepcopy(self.p)
        p["spec"]["podSelector"] = {}
        self.assertEqual(set(self.plan([], [p])["selected"]), self.all)
        p["metadata"]["namespace"] = "elsewhere"
        self.assertEqual(self.plan([], [p])["selected"], [])

    def test_fallback(self):
        for field, value in [("policyTypes", None), ("podSelector", {"matchExpressions": []}),
                             ("podSelector", {"matchLabels": None})]:
            p = deepcopy(self.p)
            p["spec"][field] = value
            self.assertTrue(self.plan([], [p])["fallbackReason"])
            self.assertEqual(set(self.plan([], [p])["selected"]), self.all)
        for before, after, baseline in [(self.app,self.app,None), ([],[],self.tam),
                                         (self.app, self.app[1:], self.tam)]:
            plan = plan_relations(self.tam, before, after, baseline)
            self.assertTrue(plan["fallbackReason"])
            self.assertEqual(set(plan["selected"]), self.all)
