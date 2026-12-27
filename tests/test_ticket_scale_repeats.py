import unittest
from scripts.ticket_scale_repeats import series, SIZES


def trial(case, first, prefix):
    return dict(case=case, first=first, commit="v1", kubernetes="k8s", cilium="cni", archive=prefix,
                runIds=[f"{prefix}-{i}" for i in range(5)], allocatable={"pods": "110"},
                stages={"reference": {"seconds": 10}, "selected": {"seconds": 11}},
                comparison={"omittedDrift": ["r110"], "sameDirectionRecall": 0})


class RepeatTests(unittest.TestCase):
    def test_preserve_negative_savings_and_misses(self):
        rows = [trial(k, v, k+v) for k in SIZES for v in ("reference", "selected")]
        summary = series(rows)["v1"]
        self.assertTrue(summary["balanced"])
        s, = summary["byFirst"]["scale-10"]["selected"]
        self.assertAlmostEqual(s["reductionPct"], -10)
        self.assertEqual(s["comparison"]["omittedDrift"], ["r110"])

    def test_no_pooling(self):
        a = trial("scale-10", "selected", "a")
        b = dict(trial("scale-10", "reference", "b"), commit="v2")
        result = series([a, b])
        self.assertEqual(len(result), 2)
        self.assertFalse(any(v["balanced"] for v in result.values()))
        with self.assertRaises(ValueError):
            series([a, dict(a, commit="v2")])

    def test_capacity_change(self):
        a = trial("scale-10", "selected", "a")
        b = dict(trial("scale-10", "reference", "b"), allocatable={"pods": "130"})
        with self.assertRaises(ValueError):
            series([a, b])


class LedgerTests(unittest.TestCase):
    def test_incomplete_and_corrupt(self):
        from pathlib import Path
        from scripts.ticket_scale_ledger import ledger, schedule
        rev = "a" * 40
        slots = schedule(rev, 2)
        self.assertEqual(slots[6]["first"], "selected")
        plan = dict(commit=rev, rounds=2, attempts=[dict(s, reason="cancelled") for s in slots])
        plan["attempts"][0].update(archive="missing.zip", sha256="0" * 64)
        result = ledger(Path("."), plan)
        self.assertFalse(result["complete"])
        self.assertEqual(result["verifiedPairs"], 0)
        self.assertEqual(result["attempts"][0]["status"], "invalid")
        self.assertEqual(result["attempts"][1]["status"], "unavailable")
        plan["attempts"].pop()
        with self.assertRaises(ValueError):
            ledger(Path("."), plan)

    def test_complete_with_misses_and_duplicate_guard(self):
        from unittest.mock import patch
        from pathlib import Path
        from scripts import ticket_scale_ledger as mod
        rev = "a" * 40
        attempts = [dict(s, archive=str(i), sha256="0"*64)
                    for i, s in enumerate(mod.schedule(rev, 1))]
        plan = dict(commit=rev, rounds=1, attempts=attempts)
        def observe(_, case, first):
            row = dict(trial(case, first, case+first), commit=rev, applicationPods=SIZES[case])
            row["stages"].update({k: dict(seconds=10, exitCode=0) for k in ("open", "baseline", "restore")})
            row["comparison"].update(referenceDrift={"r110": "under-permission"}, selectedDrift={})
            return row
        with patch.object(mod, "unpack"), patch.object(mod, "one", side_effect=observe):
            result = mod.ledger(Path("."), plan)
            self.assertTrue(result["complete"])
            stats = result["byScaleAndOrder"]["scale-10"]["selected"]
            self.assertEqual(stats["sameDirectionRecall"], 0)
            self.assertEqual(stats["missing"], 1)
            self.assertAlmostEqual(stats["medianEstimatedReductionPct"], -2.5)
            self.assertEqual(result["attempts"][0]["comparison"]["omittedDrift"], ["r110"])
            attempts.extend([dict(a, round=2) for a in mod.schedule(rev, 2)[6:]])
            for a in attempts[6:]:
                a.update(archive="duplicate", sha256="0"*64)
            plan["rounds"] = 2
            result = mod.ledger(Path("."), plan)
            self.assertFalse(result["complete"])
            self.assertIn("Repeated observation", result["seriesError"])

    def test_direction_and_empty_reference(self):
        from scripts.ticket_scale_ledger import summarize
        row = trial("scale-10", "selected", "abc")
        row.update(applicationPods=10, sha256="0"*64)
        row["stages"].update({k: dict(seconds=10, exitCode=0) for k in ("open", "baseline", "restore")})
        row["comparison"] = dict(referenceDrift={}, selectedDrift={"a": "under-permission"})
        result = summarize([row])
        self.assertIsNone(result["sameDirectionRecall"])
        self.assertEqual(result["selectedOnly"], 1)
        row["comparison"]["referenceDrift"] = {"a": "over-permission"}
        result = summarize([row])
        self.assertEqual(result["wrongDirection"], 1)
        self.assertEqual(result["missing"], 0)
        self.assertEqual(result["sameDirectionRecall"], 0)
