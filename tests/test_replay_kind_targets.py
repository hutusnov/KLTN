import unittest
from scripts.audit_s2_pair import differences
from scripts.replay_kind_targets import score


class KindScoreTests(unittest.TestCase):
    def evaluate(self, full, selected):
        row = dict(case="teastore/demo/test", phase="test",
                   planned=" ".join("teastore/" + k for k in selected))
        stages = dict(selected=dict(relations=len(selected)), reference=dict(relations=len(full)))
        return score(row, dict(stages=stages, comparison=differences(full, selected),
                               run=dict(commit="test"), predictionMatches=False))

    def test_skipped_and_incorrect(self):
        missing, extra = "under-permission", "over-permission"
        full = dict(a=missing, b=missing, c=extra, d="match", e=missing)
        result = self.evaluate(full, dict(b="match", c=missing, d=extra, e=missing))
        self.assertEqual(result["skippedAlerts"], ["a"])
        self.assertEqual(result["missedOnTested"], ["b"])
        self.assertEqual(result["reversed"], ["c"])
        self.assertEqual(result["extraAlerts"], ["d"])
        self.assertEqual(result["recall"], 0.25)

    def test_control(self):
        result = self.evaluate(dict(a="match", b="match"), dict(a="match"))
        self.assertIsNone(result["recall"])
        self.assertEqual(result["untested"], 1)
        self.assertEqual(result["skippedAlerts"], [])
