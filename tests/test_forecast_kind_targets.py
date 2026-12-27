from collections import Counter
import json
import unittest

from scripts.forecast_kind_targets import forecast, sizes
from scripts.extended_kind_schedule import ROOT


class TargetForecastTests(unittest.TestCase):
    def test_replica_projection(self):
        result = forecast()
        self.assertEqual(result, json.loads((ROOT / "kind-target-forecast.json").read_bytes()))
        self.assertFalse(result["runtimeExecuted"])
        self.assertEqual((result["fullPairs"], result["selectedPairs"]), (523, 61))
        self.assertEqual(result["uniqueRelations"], 37)
        self.assertEqual(len(result["trials"]), 14)
        labels = Counter(v for r in result["trials"] for v in r["predicted"].values())
        self.assertEqual(labels, {"under-permission": 23, "over-permission": 1})
