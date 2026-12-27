import unittest

from scripts.ticket_scope import changed_pairs


class TicketScopeTests(unittest.TestCase):
    def test_exact_single_port_removal(self):
        before = {("a", "b"): "TCP 80", ("c", "b"): "All Connections"}
        after = {("c", "b"): "All Connections"}
        self.assertEqual(changed_pairs(before, after, "b", 80), {("a", "b")})
        for invalid in (before, {}, {**after, ("a", "b"): "TCP 443"}):
            with self.assertRaises(ValueError):
                changed_pairs(before, invalid, "b", 80)
        with self.assertRaises(ValueError):
            changed_pairs(before, after, "other", 80)
