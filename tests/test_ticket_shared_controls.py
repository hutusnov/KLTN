import unittest

from scripts.ticket_shared_controls import estimate


class SharedControls(unittest.TestCase):
    def setUp(self):
        self.row = dict(archive="sample", sha256="sample", applicationPods=10,
                        comparison={k: {"r110": "under-permission"}
                                    for k in ("referenceDrift", "selectedDrift")},
                        stages={k: dict(seconds=t, exitCode=int(k in ("reference", "selected")))
                                for k,t in zip(("open","baseline","restore","reference","selected"),
                                               (10, 20, 30, 40, 20))})

    def test_each_branch_once(self):
        r = estimate(self.row)
        self.assertEqual((r["referenceEstimate"], r["selectedEstimate"]), (100, 80))
        self.assertEqual((r["commandReductionPct"], r["estimatedReductionPct"]), (50, 20))

    def test_partial_result_rejected(self):
        self.row["stages"]["selected"]["exitCode"] = 3
        with self.assertRaises(ValueError):
            estimate(self.row)

    def test_failed_restore_rejected(self):
        self.row["stages"]["restore"]["exitCode"] = 1
        with self.assertRaises(ValueError):
            estimate(self.row)
