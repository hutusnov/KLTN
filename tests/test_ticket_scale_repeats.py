import unittest
from scripts.ticket_scale_repeats import series, SIZES


def trial(case, first, prefix):
    return dict(case=case, first=first, commit="v1", kubernetes="k8s", cilium="cni", archive=prefix,
                runIds=[f"{prefix}-{i}" for i in range(5)], allocatable={"pods": "110"},
                stages={"reference": {"seconds": 10}, "selected": {"seconds": 11}},
                comparison={"omittedDrift": ["r110"], "sameDirectionRecall": 0})


class RepeatTests(unittest.TestCase):
    def test_preserve_negative_savings_and_misses(self):
        rows = [trial(k, v, k+v) for k in SIZES for v in ("reference", "selected")]
        summary = series(rows)["v1"]
        self.assertTrue(summary["balanced"])
        s, = summary["byFirst"]["scale-10"]["selected"]
        self.assertAlmostEqual(s["reductionPct"], -10)
        self.assertEqual(s["comparison"]["omittedDrift"], ["r110"])

    def test_no_pooling(self):
        a = trial("scale-10", "selected", "a")
        b = dict(trial("scale-10", "reference", "b"), commit="v2")
        result = series([a, b])
        self.assertEqual(len(result), 2)
        self.assertFalse(any(v["balanced"] for v in result.values()))
        with self.assertRaises(ValueError):
            series([a, dict(a, commit="v2")])

    def test_capacity_change(self):
        a = trial("scale-10", "selected", "a")
        b = dict(trial("scale-10", "reference", "b"), allocatable={"pods": "130"})
        with self.assertRaises(ValueError):
            series([a, b])
