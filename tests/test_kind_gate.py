import unittest

from scripts.audit_kind_gate import timeline


class KindTiming(unittest.TestCase):
    def setUp(self):
        names = ["apply-baseline", "probe-baseline", "apply-blocked", "probe-blocked",
                 "apply-open", "probe-open", "restore-baseline", "probe-restored"]
        self.steps = [dict(step=name, startedAt=f"2026-12-19T00:00:{i:02d}+00:00",
                           finishedAt=f"2026-12-19T00:00:{i+1:02d}+00:00",
                           exitCode=int(i in (3, 5))) for i, name in enumerate(names)]

    def test_complete(self):
        self.assertEqual(timeline(self.steps)["probe-restored"], 1)

    def test_missing_or_duplicated_check(self):
        for steps in (self.steps[:-1], self.steps + self.steps[-1:]):
            with self.assertRaises(ValueError):
                timeline(steps)

    def test_failed_recovery(self):
        self.steps[-1]["exitCode"] = 3
        with self.assertRaises(ValueError):
            timeline(self.steps)

    def test_swapped_recovery(self):
        self.steps[-1]["step"], self.steps[-2]["step"] = "restore-baseline", "probe-restored"
        with self.assertRaises(ValueError):
            timeline(self.steps)
