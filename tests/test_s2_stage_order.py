from unittest import TestCase

from scripts.s2_stage_order import FULL, S2, contrasts


class OrderTests(TestCase):
    def setUp(self):
        self.rounds = (1, 2, 4, 5)
        self.rows = [dict(case=str(i), first=FULL if n in (1, 4) else S2, round=n,
                          full=dict(branch=100, window=60, readiness=4),
                          s2=dict(branch=25, window=15, readiness=5 if n in (1, 4) else 3))
                     for i in range(18) for n in self.rounds]

    def test_signed_wait_and_relative_windows(self):
        result = list(contrasts(self.rows, self.rounds))[0]
        self.assertEqual(result["fullFirstReadiness"], -1)
        self.assertEqual(result["s2FirstReadiness"], 1)
        self.assertEqual(result["s2FirstWindow"], 75)

    def test_incomplete_or_reused_pair(self):
        for invalid in (self.rows[:-1], self.rows + self.rows[:1]):
            with self.assertRaises(ValueError):
                list(contrasts(invalid, self.rounds))

    def test_unbalanced_or_invalid(self):
        self.rows[0]["first"] = S2
        with self.assertRaisesRegex(ValueError, "Unbalanced"):
            list(contrasts(self.rows, self.rounds))
        self.rows[0]["first"] = FULL
        self.rows[0]["full"]["window"] = float("nan")
        with self.assertRaisesRegex(ValueError, "Invalid duration"):
            list(contrasts(self.rows, self.rounds))
