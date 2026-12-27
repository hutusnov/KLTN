import json
import unittest
from pathlib import Path

from scripts.rq2_synthetic import compare


class SyntheticPlans(unittest.TestCase):
    def test_independent_expected_sets(self):
        a = {"client-alpha-81", "guest-alpha-80", "guest-alpha-81"}
        b = {k.replace("alpha","beta") for k in a}
        out = {"client-alpha-80", "client-beta-80", "other"}
        expected = {
            "remove": a, "overlap": set(), "retarget": a, "many-targets": a|b,
            "egress": out, "combined": out|{"guest-beta-80","guest-beta-81"},
            "peer-namespace": {"client-alpha-80"},
            "namespace-label": {"client-alpha-80","client-beta-80"},
            "pod-label": set(), "unchanged": set(),
        }
        path = Path(__file__).resolve().parents[1]/"docs/experiments/rq2-synthetic.json"
        saved = json.loads(path.read_bytes())
        for split in (False, True):
            rows = list(compare(split))
            self.assertEqual(rows, list(compare(split, "renamed-")))
            self.assertEqual(rows, [r for r in saved if r["split"] == split])
            self.assertEqual({r["case"] for r in rows}, set(expected))
            for r in rows:
                self.assertEqual(set(r["modeledDrift"]), expected[r["case"]])
                self.assertFalse(r["omittedS1"] or r["omittedS2"] or r["runtimeExecuted"])
                self.assertEqual(bool(r["fallback"]), r["case"] in ("namespace-label","pod-label"))
                if r["fallback"]:
                    self.assertEqual(r["relation"],9)
                if r["case"] == "retarget":
                    self.assertEqual(r["relation"],8)
                    self.assertEqual(r["namespace"],8 if split else 9)
                if r["case"] == "unchanged":
                    self.assertEqual(r["relation"],0)
