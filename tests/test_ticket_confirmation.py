import unittest
from pathlib import Path
from scripts.ticket_confirmation import CASES, ConfirmTrial, decision, inputs, steps, ordered


class ConfirmTests(unittest.TestCase):
    def test_only_controls_expect_confirmation(self):
        for case in CASES:
            f = inputs(case)
            drift = {k for k, v in f["static_labels"].items() if v != "match"}
            self.assertTrue(drift <= set(f["plan"]["selected"]))
            self.assertEqual(decision(case)["confirmed"], not drift)
            self.assertEqual(decision(case)["exitCode"], int(bool(drift)))
        with self.assertRaises(ValueError):
            decision("unknown")

    def test_shared_probe_command(self):
        trial = object.__new__(ConfirmTrial)
        trial.root = Path("test")
        trial.flags = ["--context", "test"]
        trial.spaces = ["lab"]
        step = list(steps(inputs("price-wide")))[3]
        cmd = trial.probe_command(step, Path("output"))
        self.assertEqual(cmd[cmd.index("--strategy")+1], "change-aware")
        self.assertEqual(cmd[cmd.index("--selection-rule")+1], "relation-endpoints-v1")
        self.assertEqual(cmd[cmd.index("--output")+1], "output")
        self.assertNotIn("--confirm-partial", cmd)

    def test_confirmation_order(self):
        self.assertEqual(ordered("reference", 2, 1), (1, 2))
        self.assertEqual(ordered("selected", 2, 1), (2, 1))
        with self.assertRaises(ValueError):
            ordered("unknown", 2, 1)
