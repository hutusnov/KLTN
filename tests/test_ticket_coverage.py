import unittest
from scripts.ticket_runtime_coverage import reductions, selected_first_cost, sequence, summarize


class TicketCoverageTests(unittest.TestCase):
    def setUp(self):
        self.tam = {"relations": [dict(id=k, expected="allow") for k in "abc"]}
        self.row = dict(case="fault", first="reference", full=["a", "b"], selected=["a"],
                        drift={"a": "under-permission"}, selectedExit=1)

    def test_order_reversal_and_inconclusive_control(self):
        control = dict(self.row, case="control", selectedExit=3, drift={})
        data = summarize([self.row, dict(self.row, first="selected"), control], self.tam)
        self.assertEqual(data["coverage"], {"a": [3, 3, 2], "b": [3, 0, 0]})
        self.assertEqual(data["missing"], ["c"])
        self.assertEqual(data["uniqueDrift"], 1)
        self.assertEqual(data["hypotheticalExtraFullAttempts"], 2)

    def test_reject_duplicates_unknown_ids_and_unsupported_pass(self):
        for rows in ([self.row, self.row], [dict(self.row, selected=["a", "a"])],
                     [dict(self.row, full=["a", "d"])], [dict(self.row, selectedExit=0, drift={})]):
            with self.assertRaises(ValueError):
                summarize(rows, self.tam)

    def test_total_is_weighted_and_only_inconclusive_pairs_retry(self):
        rows = [dict(reference={"command": a}, s2={"command": b}, selectedExit=rc)
                for a, b, rc in [(10, 9, 3), (90, 9, 1)]]
        result = reductions(rows, "command")
        self.assertAlmostEqual(result["medianPairReductionPct"], 50)
        self.assertAlmostEqual(result["totalReductionPct"], 82)
        self.assertEqual(result["hypotheticalExtraSeconds"], 10)
        self.assertAlmostEqual(result["hypotheticalConfirmedReductionPct"], 72)
        self.assertAlmostEqual(reductions(rows[:1], "command")["hypotheticalConfirmedReductionPct"], -90)

    def test_sequence_cost_only_counts_second_command_for_inconclusive(self):
        base = dict(first="selected", selectedExit=3, reference={"command": 10},
                    s2={"command": 4}, sequence={"elapsedSeconds": 14.2})
        costs = selected_first_cost([base, dict(base, selectedExit=1), dict(base, first="reference")])
        self.assertEqual(costs["referenceSeconds"], 20)
        self.assertEqual(costs["measuredControlSeconds"], 14.2)
        self.assertAlmostEqual(costs["reconstructedGateSeconds"], 18.2)

    def test_reject_changed_policy_or_intervening_apply(self):
        from unittest.mock import patch
        from pathlib import Path
        import json
        record = dict.fromkeys(("inventory", "originalInventory", "controlInventory", "policySnapshot",
                               "policySnapshotSha256", "context", "tamScope", "inventoryStable"), "same")
        for changed, verb in ((True, "get"), (False, "apply")):
            evidence = [dict(record, runId="first"), dict(record, runId="second"),
                        dict(start=1, end=2), dict(start=3, end=4)]
            if changed:
                evidence[1]["policySnapshot"] = "changed"
            line = json.dumps(dict(time=2.5, command=["kubectl", "--context", "same", "--kubeconfig",
                                                      "config", verb, "ns"]))
            with patch("scripts.ticket_runtime_coverage.read", side_effect=evidence), \
                    patch.object(Path, "read_text", return_value=line), self.assertRaises(ValueError):
                sequence(Path("."), "selected")
