import unittest
from pathlib import Path

from scripts.prepare_s2 import prepare_sizes, prepare, read
from scripts.s2_large_plan import LARGE, summarize


class LargePlan(unittest.TestCase):
    def test_large(self):
        plan = prepare_sizes("large", LARGE, "medium")
        result = summarize(plan)
        expected = Path(__file__).resolve().parents[1] / "docs/experiments/s2-large-plan.json"
        self.assertEqual(result, read(expected))
        self.assertFalse(result["runtimeExecuted"])
        self.assertEqual(len(plan["schedule"]), 90)
        self.assertEqual(result["fullPeakExcludingSystem"], 199)
        self.assertEqual(result["fullPrimaryPerRound"], 18 * (1091 + 357))
        self.assertEqual(result["selectedPrimaryPerRound"], 9 * (132 + 12))
        medium = prepare("medium")
        self.assertEqual(medium["schedule"], plan["schedule"])
        for key, case in plan["cases"].items():
            self.assertEqual(case["selected"], medium["cases"][key]["selected"])
            self.assertTrue(result["s2ByCase"][key]["withinProbeLimits"])
        case["plannedAttempts"]["full-matrix"] += 1
        with self.assertRaisesRegex(ValueError, "budgets differ"):
            summarize(plan)
