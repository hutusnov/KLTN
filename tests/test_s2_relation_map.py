import csv
import unittest
from collections import Counter

from scripts.s2_relation_map import BASE, rows


class RelationMapTests(unittest.TestCase):
    def test_frozen_map_and_priority(self):
        data = rows()
        with (BASE / "s2-relation-map.csv").open(encoding="utf8") as stream:
            self.assertEqual(list(csv.DictReader(stream)),
                             [{key: str(value) for key, value in r.items()} for r in data])
        for scale in ("small", "medium"):
            group = [r for r in data if r["profile"] == scale]
            self.assertEqual(len(group), 44)
            self.assertFalse(any(r["runtimeExecuted"] for r in group))
            priority = {r["relation"]: r for r in group if r["priority"]}
            self.assertEqual(priority["teastore/r008"]["offset"], 41)
            self.assertEqual(Counter(r["predicted"] for r in priority.values()),
                             {"under-permission": 5, "over-permission": 2})
