import unittest
from collections import Counter
from pathlib import Path

from scripts.compare_intent_reference import alerts, read


class ReferenceTests(unittest.TestCase):
    def test_conformance_and_intent_can_differ_in_both_directions(self):
        fixed = {"a": "deny", "b": "allow"}
        changed = {"a": "allow", "b": "deny"}
        self.assertEqual(alerts(changed, changed), {})
        self.assertEqual(alerts(changed, fixed), {"a": "over-permission", "b": "under-permission"})
        self.assertEqual(alerts(fixed, fixed), {})
        self.assertEqual(alerts(fixed, changed), {"a": "under-permission", "b": "over-permission"})

    def test_missing_or_ambiguous_observations(self):
        for actual in ({}, {"a": "unknown"}, {"b": "allow"}):
            with self.assertRaises(ValueError):
                alerts(actual, {"a": "allow"})

    def test_original_rounds(self):
        data = read(Path(__file__).resolve().parents[1] / "docs/experiments/intent-reference.json")
        self.assertFalse(data["runtimeExecuted"])
        ids = [rid for scale in ("small", "medium") for r in data[scale]["cases"]
               for rid in r["runIds"].values()]
        self.assertEqual(len(set(ids)), 72)
        for key in ("small", "medium"):
            self.assertEqual(data[key]["scope"], 47)
            self.assertEqual(data[key]["baselineVsIntent"], {})
            cases = data[key]["cases"]
            self.assertEqual(len({r["case"] for r in cases}), 18)
            self.assertEqual(sum(not r["tam"] for r in cases), 2)
            self.assertEqual(Counter(v for r in cases for v in r["tam"].values()),
                             {"over-permission": 4, "under-permission": 12})
            for r in cases:
                self.assertEqual(set(r["runIds"]), {"teastore", "online-boutique"})
                self.assertEqual(r["changed"], {})
                self.assertEqual(r["tam"], r["baseline"])
                self.assertEqual(r["tam"], r["policyVsIntent"])
                self.assertNotIn("teastore/r008", r["tam"])
