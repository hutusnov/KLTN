from unittest import TestCase

from scripts.rq3_window import union_seconds


class WindowTests(TestCase):
    def test_parallel_controls(self):
        self.assertEqual(union_seconds([(3, 6), (1, 4), (2, 3), (7, 10)]), 8)

    def test_identical_intervals(self):
        self.assertEqual(union_seconds([(1, 5)] * 3), 4)

    def test_invalid_clocks(self):
        for interval in [(3, 2), (0, float("nan")), (2, float("inf"))]:
            with self.assertRaises(ValueError):
                union_seconds([interval])
