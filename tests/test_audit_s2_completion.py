import csv
import unittest

from scripts.audit_s2_completion import record
from scripts.preflight_s2_medium import DOCS, read


class MediumCompletionTests(unittest.TestCase):
    def test_reused_slot_or_id(self):
        seen, runs = set(), set()
        record(seen, runs, [(1, 6)], ["a"])
        for slots, ids in [([(1, 6)], ["b"]), ([(1, 7)], ["a"]), ([(1, 7)], ["b", "b"])]:
            with self.assertRaises(ValueError):
                record(seen, runs, slots, ids)
        self.assertEqual(seen, {(1, 6)})
        self.assertEqual(runs, {"a"})

    def test_recovered_attempt_is_not_counted_twice(self):
        result = read(DOCS / "s2-medium-completion.json")
        blocks = result["blocks"]
        self.assertEqual(blocks[0]["excluded"][0]["index"], 6)
        self.assertNotIn([1, 6], blocks[0]["slots"])
        self.assertEqual(blocks[1]["slots"][0], [1, 6])
        self.assertEqual([s for b in blocks for s in b["slots"]], [[1, i] for i in range(18)])
        self.assertEqual(result["uniqueRuns"], 2 * (3 * len(blocks) + 3 * 18))
        self.assertFalse(result["pooledTiming"])
        with (DOCS / "s2-medium-remaining.csv").open(encoding="utf8") as f:
            self.assertEqual(result["missing"], [[int(r["round"]), int(r["index"])] for r in csv.DictReader(f)])
