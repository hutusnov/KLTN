import unittest
import tempfile
from pathlib import Path

from scripts.remaining_s2 import FULL, S2, remaining, build, detection_counts


class PendingTests(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(round=n, index=0, key="app/test", order=order)
                     for n, order in enumerate(([FULL, S2], [S2, FULL], [FULL, S2]), 1)]
        self.plan = dict(profile="small", schedule=self.rows, cases={
            "app/test": dict(plannedAttempts={FULL: 83, S2: 6}, after=[])})
        self.batches = [dict(profile="small", pairs=[row]) for row in self.rows]

    def test_only_completed_slots_are_removed(self):
        left, = remaining(self.plan, self.batches[1:])
        self.assertEqual((left["round"], left["first"], left["s2Planned"]), (1, FULL, 6))
        self.assertEqual(list(remaining(self.plan, self.batches)), [])
        self.assertEqual(len(list(remaining(self.plan, []))), 3)

    def test_repeated_or_incompatible_slot_fails(self):
        for extra in (self.batches[0], dict(profile="medium", pairs=[]),
                      dict(profile="small", pairs=[dict(self.rows[2], key="unknown")]),
                      dict(profile="small", pairs=[dict(self.rows[2], order=[S2, FULL])])):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                list(remaining(self.plan, [self.batches[0], extra]))

    def test_recovery_must_identify_a_separate_medium_block(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dest = root / "plan"
            for kind, failed in (("small", []), ("medium", [root])):
                with self.assertRaisesRegex(ValueError, "separate medium"):
                    build(dest, [[kind, str(root)]], failed, [root])
                self.assertFalse(dest.exists())

    def test_direction_counts_and_controls(self):
        row = dict(round=1, index=0, key="a/fault",
                   referenceDrift={"a": "over-permission", "b": "under-permission"},
                   selectedDrift={"a": "under-permission"})
        control = dict(row, index=1, key="a/equivalent-peer", referenceDrift={})
        result = detection_counts([row, dict(row, round=2), control])
        self.assertEqual((result["slots"], result["distinctCases"]), (3, 2))
        self.assertEqual(result["controlSlots"], 1)
        self.assertEqual(result["controlAlerts"], {FULL: 0, S2: 1})
        self.assertEqual(result["relationDrifts"][FULL]["over-permission"], 2)
        self.assertEqual(result["relationDrifts"][S2]["under-permission"], 3)
        self.assertEqual(sum(result["sameDirectionHits"].values()), 0)
        self.assertEqual(result["differingSlots"], 3)
        with self.assertRaises(ValueError):
            detection_counts([row, row])
        with self.assertRaises(ValueError):
            detection_counts([dict(row, selectedDrift={"a": "untested"})])
