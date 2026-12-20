import json
import unittest

from scripts.s2_ci_mix import benefit, scenarios, SOURCE


class MixTests(unittest.TestCase):
    def test_handoff_only_on_retry(self):
        self.assertEqual(benefit(100, 90, 10, 5), 90)
        self.assertEqual(benefit(0, 90, 10, 5), -15)
        self.assertEqual(benefit(10, 90, 10), 0)
        self.assertEqual(benefit(10, 90, 10, 5), -4.5)
        for pct in (-1, 101, float("nan")):
            with self.assertRaises(ValueError):
                benefit(pct, 90, 10)

    def test_published_inputs(self):
        data = json.loads(SOURCE.read_bytes())
        rows = list(scenarios(data))
        self.assertEqual(len(rows), 36)
        self.assertEqual({r["target"]: r["secondsSaved"] for r in rows
                          if r["scale"] == "medium" and r["rejectPct"] == 10},
                         {"teastore": -54.511, "online-boutique": 38.723})
        data[0]["targets"]["teastore"]["breakEvenRejectPct"] = 0
        with self.assertRaisesRegex(ValueError, "crossover"):
            list(scenarios(data))
