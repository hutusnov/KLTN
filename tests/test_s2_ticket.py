"""Offline Train Ticket paired pilot. No cloud or cluster access."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock

from scripts.pre_policy_scale import deploy_fresh, prepare_open
from scripts.prepare_s2 import FULL, S2, STATION, TICKET, prepare, read


class TicketPilot(TestCase):
    def test_station_partial_detection(self):
        import csv
        import json
        from scripts.prepare_s2 import ROOT
        from scripts.summarize_s2 import ticket_diagnostics

        plan = prepare(STATION)
        self.assertEqual(plan["inputs"], prepare(TICKET)["inputs"])
        self.assertEqual([r["order"] for r in plan["schedule"]], [[FULL, S2], [S2, FULL]])
        (key, case), = plan["cases"].items()
        self.assertEqual(case["plannedAttempts"], {FULL: 216, S2: 12})
        with (ROOT.parent / "docs/experiments/npguard-ticket.csv").open(encoding="utf8") as f:
            row, = [r for r in csv.DictReader(f) if r["target"] == "app-ts-station-service"
                    and r["mutation"] == "missing-rule" and r["tam"] == "static"]
        full = json.loads(row["drift"])
        chosen = {TICKET + "/" + rid for rid in case["selected"][TICKET]}
        self.assertEqual(chosen, set(full) | {"train-ticket/r200"})
        ids = {TICKET + "/" + r["id"] for r in plan["inputs"][TICKET]["tam"]["relations"]}
        selected = dict(full)
        del selected["train-ticket/r004"]
        pair = dict(key=key, round=1, referenceDrift=full, selectedDrift=selected, untested=ids - chosen)
        result = ticket_diagnostics(plan, [pair])
        self.assertFalse(result["mainEvaluationEligible"])
        report, = result["comparisons"]
        self.assertTrue(report["fullAlertsMatch"])
        self.assertFalse(report["selectedAlertsMatch"])
        self.assertEqual(report["untestedCount"], 204)
        self.assertEqual((report["matchedFullCount"], report["fullDriftCount"]), (10, 11))
        self.assertEqual(report["selectedOnly"], [])

    def test_same_inputs_and_counterbalanced_pairs(self):
        plan = prepare(TICKET)
        initial = prepare_open(TICKET)
        self.assertEqual(initial["counts"][TICKET]["paths"], {"allow": 148, "deny": 68})
        for k in ("app", "controls", "tam"):
            self.assertEqual(initial["inputs"][TICKET][k], plan["inputs"][TICKET][k])
        self.assertEqual(len(plan["schedule"]), 6)
        for key, case in plan["cases"].items():
            self.assertEqual(case["selected"], {TICKET: ["r110", "r150"]})
            self.assertEqual(case["plannedAttempts"], {FULL: 216, S2: 2})
            self.assertEqual(case["fallback"], {})
            orders = [row["order"] for row in plan["schedule"] if row["key"] == key]
            self.assertCountEqual(orders, [[FULL, S2], [S2, FULL]])

    def test_deployment_blocked_before_create(self):
        plan = prepare_open(TICKET)
        node = {"metadata": {"name": "worker"}, "status": {
            "allocatable": {"cpu": "16", "memory": "32Gi", "pods": "110"},
            "conditions": [{"type": "Ready", "status": "True"}]}}
        replies = {"nodes": {"items": [node]}, "daemonset": {},
                   "namespace": {"metadata": {"uid": "fresh", "labels": {"netpolguard-lab": "rq-single"}}},
                   "networkpolicy": {"items": [plan["inputs"][TICKET]["sentinel"]]}}
        def query(verb, resource, *args):
            self.assertEqual(verb, "get")
            return replies.get(resource, {"items": []})
        with TemporaryDirectory() as folder:
            block = SimpleNamespace(plan=plan, dest=Path(folder), kube=Mock(side_effect=query))
            with self.assertRaisesRegex(ValueError, "Insufficient capacity"):
                deploy_fresh(block)
            result = read(block.dest / "preflight-resources.json")
            self.assertEqual(result["podShortfall"], 1)
            self.assertEqual(result["probePods"], 40)
            self.assertFalse(result["passed"])

    def test_shared_miss_is_visible_even_when_strategies_agree(self):
        from scripts.summarize_s2 import ticket_diagnostics
        plan = prepare(TICKET)
        missing = dict(key="train-ticket/peer-mismatch", round=1, referenceDrift={},
                       selectedDrift={}, untested=["train-ticket/r110"])
        negative = dict(missing, key="train-ticket/equivalent-peer")
        observed = dict(missing, key="train-ticket/extra-peer",
                        referenceDrift={"train-ticket/r150": "over-permission"},
                        selectedDrift={"train-ticket/r150": "over-permission"})
        result = ticket_diagnostics(plan, [missing, negative, observed])
        self.assertFalse(result["mainEvaluationEligible"])
        miss, control, hit = result["comparisons"]
        self.assertFalse(miss["fullAlertsMatch"] or miss["selectedAlertsMatch"])
        self.assertEqual(miss["missedByBoth"], ["train-ticket/r110"])
        self.assertEqual(miss["untestedExpectedDrift"], ["train-ticket/r110"])
        for row in (control, hit):
            self.assertTrue(row["fullAlertsMatch"] and row["selectedAlertsMatch"])
            self.assertEqual(row["untestedCount"], 1)
            self.assertFalse(row["missedByBoth"])
        with self.assertRaisesRegex(ValueError, "untested"):
            ticket_diagnostics(plan, [dict(observed, untested=["train-ticket/r150"])])
        with self.assertRaisesRegex(ValueError, "labels changed"):
            ticket_diagnostics(dict(plan, caseDigest="invalid"), [negative])
