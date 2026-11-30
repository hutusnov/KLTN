from collections import namedtuple
import unittest
from unittest.mock import patch

from netpolguard.experiments.resources import snapshot, interval


class ResourceTests(unittest.TestCase):
    def test_procfs_units_and_scope(self):
        Times = namedtuple('Times', 'user system')
        with patch('sys.platform', 'linux'), patch('pathlib.Path.read_text', return_value='VmRSS:\t123 kB\n'), \
             patch('os.times', return_value=Times(2, 1)):
            start = snapshot()
        self.assertEqual(start['rssBytes'], 123 * 1024)
        end = dict(start, cpuUserSeconds=3, cpuSystemSeconds=1.5,
                   monotonicSeconds=start['monotonicSeconds'] + 4)
        report = interval(start, end)
        self.assertEqual(report['cpuUserSeconds'], 1)
        self.assertEqual(report['cpuSystemSeconds'], .5)
        self.assertFalse(report['rssIsPeak'])
        self.assertIn('probe Pods', report['excludes'])

    def test_missing_memory_is_null_not_zero(self):
        with patch('sys.platform', 'linux'), patch('pathlib.Path.read_text', side_effect=OSError):
            result = snapshot()
        self.assertIsNone(result['rssBytes'])
        self.assertTrue(result['rssUnavailableReason'])

    def test_live_process_counters(self):
        start = snapshot()
        sum(i * i for i in range(10000))
        end = snapshot()
        report = interval(start, end)
        self.assertGreaterEqual(report['cpuUserSeconds'], 0)
        self.assertGreaterEqual(report['elapsedSeconds'], 0)
