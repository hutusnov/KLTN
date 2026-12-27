import unittest
from scripts.vm_probe_costs import CONTROLS, costs, count_controls


class VmCostTests(unittest.TestCase):
    def test_common_commands_count_once_and_exclude_alternative(self):
        times = dict(open=20, baseline=30, restore=50, reference=100, selected=40)
        row = costs({k: dict(seconds=v) for k, v in times.items()})
        self.assertEqual(row["commandReductionPct"], 60)
        self.assertEqual(row["modeledReductionPct"], 30)

    def test_control_sequence(self):
        evidence = {k: [dict(kind=v, healthy=True) for v in seq] for k, seq in CONTROLS.items()}
        samples = [dict(controlEvidence=evidence)]
        self.assertEqual(count_controls(samples), 5)
        evidence["after"][1]["healthy"] = False
        with self.assertRaises(ValueError):
            count_controls(samples)
        evidence["after"].pop()
        with self.assertRaises(ValueError):
            count_controls(samples)
