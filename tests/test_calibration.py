from copy import deepcopy
import unittest
from unittest.mock import patch

from scripts.run_teastore_calibration import accepted
from scripts import aws_ci_lab


class CalibrationTests(unittest.TestCase):
    def test_one_complete_sample_with_cleanup_is_not_benchmark_acceptance(self):
        sample = {'status': 'incomplete', 'baselineRuns': [{'qualified': True}],
                  'cases': [], 'cleanup': {'passed': True}, 'baselineAccepted': False}
        self.assertTrue(accepted(sample))
        for key, value in [('status', 'failed'), ('baselineRuns', []),
                           ('cleanup', {'passed': False}), ('baselineAccepted', True),
                           ('baselineRuns', [{'qualified': False}])]:
            broken = deepcopy(sample)
            broken[key] = value
            self.assertFalse(accepted(broken))

    def test_aws_routes_to_calibration_runner(self):
        with patch.object(aws_ci_lab, 'send', return_value='command') as send, \
             patch.object(aws_ci_lab, 'wait_command', return_value={'Status': 'Success'}):
            aws_ci_lab.execute_lab('i-test', 'teastore-calibration')
            self.assertIn('scripts/run_teastore_calibration.py', send.call_args.args[1])
            self.assertIn('/runtime/teastore-calibration', send.call_args.args[1])
