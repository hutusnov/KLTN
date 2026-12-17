"""Offline Train Ticket paired pilot. No cloud or cluster access."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock

from scripts.pre_policy_scale import deploy_fresh, prepare_open
from scripts.prepare_s2 import FULL, S2, TICKET, prepare, read


class TicketPilot(TestCase):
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
