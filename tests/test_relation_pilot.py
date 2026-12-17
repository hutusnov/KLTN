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

    def test_revision_selector_mixed_with_static_change(self):
        from netpolguard.probe_planner import build_plan
        revision = deepcopy(self.p)
        revision["metadata"]["name"] = "version-only"
        revision["spec"]["podSelector"] = {"matchLabels": {"pod-template-hash": "97f6d4fd7"}}
        revision["spec"]["ingress"] = [{"from": [{"podSelector": {
            "matchLabels": {"npg-helper": "npg-outsider"}}}], "ports": [{"protocol": "TCP", "port": 8080}]}]
        baseline = read(ROOT/"extended-candidates-v2/teastore/baseline.json")["items"]
        db = next(p for p in baseline if p["metadata"]["name"] == "app-teastore-db")
        changed = deepcopy(db)
        changed["spec"]["ingress"] = []
        self.assertEqual(set(self.plan([db], [changed])["selected"]), {"r005", "r016"})
        from netpolguard.mutations.model import evaluate
        pods = [{"kind": "Pod", "metadata": {**obj["metadata"], "labels": deepcopy(
            obj["spec"]["template"]["metadata"]["labels"])}}
            for obj in self.app if obj["kind"] == "Deployment"]
        auth = next(p for p in pods if p["metadata"]["name"] == "teastore-auth")
        auth["metadata"]["labels"]["pod-template-hash"] = "97f6d4fd7"
        base = evaluate(pods + baseline, self.tam)
        modified = evaluate(pods + [changed if p is db else p for p in baseline] + [revision], self.tam)
        self.assertEqual({k for k in base if base[k] != modified[k]}, {"r005", "r015"})
        self.assertEqual((base["r015"], modified["r015"]), ("deny", "allow"))
        for old, new in (([db], [changed, revision]), ([changed, revision], [db])):
            plan = build_plan(self.tam, "change-aware", self.app + old, self.app + new,
                              self.tam, selection_rule="relation-endpoints-v1")
            self.assertEqual(plan["fallbackReason"], "runtime-revision-selector")
            self.assertEqual({x["relationId"] for x in plan["selectedRelations"]}, self.all)
        revision["metadata"]["namespace"] = "elsewhere"
        self.assertEqual(set(self.plan([db], [changed, revision])["selected"]), {"r005", "r016"})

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

    def test_multiple_changes_and_overlapping_destinations(self):
        policies = read(ROOT/"extended-candidates-v2/teastore/baseline.json")["items"]
        second = deepcopy(policies[1])
        duplicate = deepcopy(second)
        duplicate["metadata"]["name"] = "overlap"
        result = self.plan([self.p, second], [duplicate])
        expected = {r["id"] for r in self.tam["relations"]
                    if r["destination"] in ("teastore-auth", "teastore-db")}
        self.assertEqual(set(result["selected"]), expected)
        self.assertIsNone(result["fallbackReason"])

    def test_frozen_comparison(self):
        import csv
        from pathlib import Path
        from scripts.rq2_extended_pilot import generate

        path = Path(__file__).resolve().parents[1]/"docs/experiments/rq2-pilot.csv"
        with path.open(encoding="utf8") as stream:
            rows = list(csv.DictReader(stream))
        for size in ("small", "medium"):
            actual = list(generate(size))
            self.assertEqual([{k:str(v) for k,v in row.items()} for row in actual],
                             [r for r in rows if r["profile"] == size])
            self.assertEqual(len({r["target"] for r in actual}), 16)
            self.assertEqual(len({r["afterSha256"] for r in actual}), 48)
            self.assertFalse(any(r["omitted"] for r in actual))
            self.assertEqual(sum(bool(r["modeledDrift"]) for r in actual), 31)
            web = next(r for r in actual if r["target"] == "app-teastore-webui"
                       and r["mutation"] == "missing-rule")
            self.assertEqual(web["selected"], "teastore/r021")
            self.assertFalse(web["modeledDrift"])

class TrainTicketScope(unittest.TestCase):
    def test_static_rows_against_tam_by_destination(self):
        from scripts.rq2_extended_pilot import review_tam

        _, tam, _ = load("train-ticket", 1)
        self.check_rows(tam, "train-ticket", "static")
        candidate = review_tam(tam)
        self.assertEqual(len(tam["relations"]), 216)
        self.assertEqual(candidate["relations"][:216], tam["relations"])
        self.assertEqual(len(candidate["relations"]), 225)
        self.check_rows(candidate, "train-ticket-review", "review")

    def check_rows(self, tam, profile, suffix):
        import csv
        from scripts.rq2_extended_pilot import generate

        path = ROOT.parent / f"docs/experiments/train-ticket-{suffix}.csv"
        with path.open(encoding="utf8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        expected = {"missing-rule": "allow", "extra-peer": "deny", "duplicate-peer": None}
        remaining = {("app-" + r["destination"], mode)
                     for r in tam["relations"] for mode in expected}
        self.assertEqual(len(remaining), 204)
        for row in rows:
            target, mode = row["target"], row["mutation"]
            remaining.remove((target, mode))
            scope = {"train-ticket/" + r["id"]: r["expected"] for r in tam["relations"]
                     if "app-" + r["destination"] == target}
            drift = {key for key, value in scope.items() if value == expected[mode]}
            self.assertEqual(set(row["selected"].split()), set(scope))
            self.assertEqual(set(row["modeledDrift"].split()), drift)
            self.assertEqual(row["omitted"], "")
            self.assertEqual(int(row["relation"]), len(scope))
            self.assertEqual(row["profile"], profile)
            self.assertEqual(int(row["full"]), len(tam["relations"]))
            self.assertEqual(row["namespace"], row["full"])
            self.assertEqual(row["runtimeExecuted"], "False")
        self.assertFalse(remaining)
        for saved, generated in zip(rows[:3], generate(profile)):
            self.assertEqual(saved, {k: str(v) for k, v in generated.items()})

    def test_same_mutations_across_revisions(self):
        import csv
        rows = []
        for suffix in ("static", "review"):
            path = ROOT.parent / f"docs/experiments/train-ticket-{suffix}.csv"
            with path.open(encoding="utf8", newline="") as stream:
                rows.append(list(csv.DictReader(stream)))
        for old, new in zip(*rows, strict=True):
            for key in ("target", "mutation", "afterSha256"):
                self.assertEqual(old[key], new[key])
            self.assertLessEqual(set(old["modeledDrift"].split()), set(new["modeledDrift"].split()))
