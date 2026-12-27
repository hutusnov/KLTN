import unittest

from netpolguard.remediation.suggestion import inline_range


class InlineRangeTests(unittest.TestCase):
    def test_one_line(self):
        self.assertEqual(inline_range("a\nb\nc\n", "a\nx\nc\n", "@@ -2 +2 @@"),
                         (2, 2, "x\n"))

    def test_anchor_at_start(self):
        self.assertEqual(inline_range("b\n", "a\nb\n", "@@ -0,0 +1 @@"),
                         (1, 1, "a\nb\n"))

    def test_delete_at_end(self):
        self.assertEqual(inline_range("a\nb\n", "a\n", "@@ -1 +1,2 @@"),
                         (1, 2, "a\n"))

    def test_cross_hunks(self):
        for diff in ("", "@@ -1 +1 @@\n@@ -3 +3 @@", "@@ -2 +2,0 @@"):
            with self.assertRaisesRegex(ValueError, "visible hunk"):
                inline_range("a\nb\nc\n", "x\nb\ny\n", diff)
