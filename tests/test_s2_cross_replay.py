import unittest

from scripts.s2_cross_replay import compare


class CrossReplayTests(unittest.TestCase):
    def test_same_count_different_location(self):
        old = dict(a="match", b="under-permission")
        new = dict(a="under-permission", b="match")
        result = compare(old, new, new)
        self.assertEqual(result["fullChanged"], 2)
        self.assertEqual(result["selectedChanged"], 2)

    def test_direction_and_unmeasured_drift(self):
        old = dict(a="over-permission", b="under-permission")
        new = dict(a="under-permission", b="untested")
        result = compare(old, old, new)
        self.assertEqual(result["selectedChanged"], 1)
        self.assertEqual(result["skippedPreviousDrift"], 1)
        self.assertEqual(result["observed"], 1)
        self.assertEqual(result["match"], 0)

    def test_missing_or_inconclusive_reference(self):
        with self.assertRaises(ValueError):
            compare(dict(a="match"), dict(b="match"), dict(a="match"))
        with self.assertRaises(ValueError):
            compare(dict(a="untested"), dict(a="match"), dict(a="match"))
