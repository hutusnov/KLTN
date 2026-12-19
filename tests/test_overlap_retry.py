import unittest

from scripts.audit_overlap_retry import timing
from scripts.run_overlap_retry import partial


class OverlapTests(unittest.TestCase):
    def test_require_completed_subset(self):
        labels = dict.fromkeys("abcd", "match")
        report = dict(exitCode=3, runtimeStatus="complete", runtimeExecuted=True,
                      summary=dict(untested=5))
        partial(report, labels)
        for change in (dict(exitCode=1), dict(runtimeExecuted=False), dict(runtimeStatus="not-run")):
            with self.assertRaises(ValueError):
                partial(dict(report, **change), labels)
        with self.assertRaises(ValueError):
            partial(report, dict(labels, a="over-permission"))

    def test_nonoverlapping_timers(self):
        t = dict(start=1, selectedEnd=2*10**9, retry=3*10**9, finish=6*10**9+1)
        self.assertEqual(timing(t, 1, 3)["outsideCLI"], 2)
        with self.assertRaises(ValueError):
            timing(dict(t, retry=10), 1, 3)
        with self.assertRaises(ValueError):
            timing(t, 1, 4)
