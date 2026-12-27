import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.summarize_s2 import collect, describe, FULL, S2


class SummaryTests(unittest.TestCase):
    def setUp(self):
        self.pair = dict(order=[FULL, S2], attempts={FULL: 12, S2: 4}, timeReductionPct=-10,
                         probeWindowReductionPct={"a": 50}, referenceDrift={"r": "over"},
                         selectedDrift={}, omittedDrift=["r"], disagreementOnTested=[])
        row = dict(round=1, index=1, key="a/x", order=[FULL, S2])
        self.plan = dict(inputs={"a": {"tam": {}}}, profile="small", before=[],
                         schedule=[row, dict(row, index=2)],
                         cases={"a/x": dict(app="a", after=[], plannedAttempts=self.pair["attempts"])})
        self.files = {"block.json": dict(start=1, rows=[row], git="test"),
                      "complete.json": dict(end=2, pairs=1), "before.json": [],
                      "nodes.json": {"items": [{"status": dict(capacity={"cpu": "4"},
                                                             nodeInfo={"kubeletVersion": "v1"})}]},
                      "version.json": {"serverVersion": {"gitVersion": "v1"}},
                      "cilium.json": ["cilium"], "tam.json": {}, "order.json": row,
                      "after.json": [], "verified.json": self.pair}

    def run_blocks(self, *roots, reuse=False, failed=False):
        def read(path):
            if path.name == "evidence.json":
                return {"runId": "same" if reuse else str(path)}
            return self.files[path.name]

        def measure(folder, *args):
            return {"r": "under" if failed and "restored" in folder.parts else "match"}, 1, {}

        with (patch("scripts.summarize_s2.read", read), patch("scripts.summarize_s2.build_plan"),
              patch("scripts.summarize_s2.measure", measure),
              patch("scripts.summarize_s2.audit", return_value=self.pair)):
            return collect(self.plan, list(map(Path, roots)))

    def test_partial_and_complete(self):
        data = self.run_blocks("one")
        self.assertFalse(data["scheduleComplete"])
        self.assertEqual(data["missing"], self.plan["schedule"][1:])
        self.assertEqual(data["byApplication"]["a"]["sameDirectionRecall"], 0)
        self.plan["schedule"].pop()
        self.assertTrue(self.run_blocks("one")["scheduleComplete"])

    def test_invalid_blocks(self):
        with self.assertRaisesRegex(ValueError, "duplicate slot"):
            self.run_blocks("one", "two")
        with self.assertRaisesRegex(ValueError, "Repeated"):
            self.run_blocks("one", reuse=True)
        with self.assertRaisesRegex(ValueError, "restoration"):
            self.run_blocks("one", failed=True)
        self.files["verified.json"] = {}
        with self.assertRaisesRegex(ValueError, "summary"):
            self.run_blocks("one")

    def test_no_drift_and_skipped_window(self):
        control = dict(self.pair, app="a", timeReductionPct=20, referenceDrift={},
                       omittedDrift=[], probeWindowReductionPct={"a": None})
        self.assertIsNone(describe([control])["sameDirectionRecall"])
        self.assertIsNone(describe([control])["medianTargetWindowReductionPct"])
        data = describe([dict(self.pair, app="a"), control])
        self.assertEqual(data["medianWallReductionPct"], 5)
        self.assertEqual(data["slowerPairs"], 1)
        self.assertEqual(data["skippedTargetWindows"], 1)
        self.assertEqual(data["medianTargetWindowReductionPct"], 50)
        self.assertEqual(data["noReferenceDriftPairs"], 1)
