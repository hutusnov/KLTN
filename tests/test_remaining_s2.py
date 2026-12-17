import unittest

from scripts.remaining_s2 import FULL, S2, remaining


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
