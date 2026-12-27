import unittest

from scripts.scale_stage_costs import split_sample


def interval(a, b):
    return {"startedMonotonic": a, "finishedMonotonic": b, "healthy": True}


class StageCosts(unittest.TestCase):
    def setUp(self):
        self.c = {
            "before": [interval(0, 1), interval(0, 2), interval(1, 3)],
            "after": [interval(6, 7), interval(6, 8)],
            "sampleStartedMonotonic": 3,
            "sampleFinishedMonotonic": 5,
        }

    def test_parallel_controls_counted_once(self):
        self.assertEqual(split_sample({"controlEvidence": self.c}), (3, 2, 2))

    def test_overlap_rejected(self):
        self.c["sampleStartedMonotonic"] = 2
        with self.assertRaises(ValueError):
            split_sample({"controlEvidence": self.c})

    def test_missing_control_rejected(self):
        self.c["after"].pop()
        with self.assertRaises(ValueError):
            split_sample({"controlEvidence": self.c})
