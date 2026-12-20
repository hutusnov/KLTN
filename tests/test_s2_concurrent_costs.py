import unittest

from scripts.s2_concurrent_costs import concurrent


class ControlWindows(unittest.TestCase):
    def test_overlap(self):
        row = concurrent(([(0, 5)], [(5, 7)], [90]), ([(2, 6)], [(6, 8)], [90]), 9)
        self.assertEqual(row, dict(target=5, other=4, simultaneous=3, anyControl=6,
                                   controlDuringPrimary=1, controlWithoutPrimary=5, branch=9))

    def test_clock_and_duration(self):
        left = ([(0, 1)], [(1, 2)], [90])
        with self.assertRaisesRegex(ValueError, "Incompatible"):
            concurrent(left, ([(2, 3)], [(3, 4)], [91]), 5)
        with self.assertRaisesRegex(ValueError, "Outside"):
            concurrent(left, left, 1)
