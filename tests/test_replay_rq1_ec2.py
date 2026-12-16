import unittest

from scripts.replay_rq1_ec2 import ROOT, metrics, read, score


class ReplayTests(unittest.TestCase):
    def test_direction_and_binary_classification(self):
        expected = dict(a="match", b="over-permission", c="under-permission", d="match")
        actual = dict(a="over-permission", b="match", c="over-permission", d="match")
        result = metrics(score(expected, actual))
        for key in ("precision", "recall", "f1", "falsePositiveRate"):
            self.assertEqual(result[key], 0.5)
        self.assertEqual(result["wrongDirection"], 1)
        with self.assertRaises(ValueError):
            score(expected, dict(actual, a="inconclusive"))
        with self.assertRaises(ValueError):
            score(expected, {})

    def test_controls_and_denominators(self):
        data = read(ROOT.parent / "rq1-replay.json")
        self.assertEqual(data["labels"], "preliminary")
        self.assertEqual(data["fullMatrixOams"], 360)
        groups = data["byMutation"]
        self.assertEqual(len(groups), 9)
        for row in groups.values():
            self.assertEqual(row["pairs"], 20)
            self.assertEqual(sum(row[k] for k in ("tp", "fp", "tn", "fn")), 960)
        for key in ("tp", "tn", "fp", "fn", "over", "under", "wrongDirection"):
            self.assertEqual(sum(r[key] for r in groups.values()), data["overall"][key])
        control = groups["equivalent-peer"]
        self.assertEqual(control["falsePositiveRate"], 0)
        for key in ("precision", "recall", "f1"):
            self.assertIsNone(control[key])
