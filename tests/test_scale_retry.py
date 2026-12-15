import unittest

from scripts.audit_scale_retry import replacement


class RetryAudit(unittest.TestCase):
    def setUp(self):
        self.case = {
            "round": 5,
            "application": "teastore",
            "case": "port-mismatch",
            "order": ["full-matrix", "change-aware"],
        }
        self.row = {**self.case, "profile": "medium", "index": 1, "block": "new"}

    def audit(self, rows):
        return replacement(rows, "medium", 1, self.case, "new")

    def test_old_round_is_not_replacement(self):
        self.assertEqual(self.audit([{**self.row, "round": 4}]), "pending")

    def test_one_replacement(self):
        self.assertEqual(self.audit([self.row]), "verified")

    def test_mixed_or_reordered_result(self):
        for rows in (
            [self.row, self.row],
            [{**self.row, "block": "old"}],
            [{**self.row, "order": self.case["order"][::-1]}],
        ):
            with self.assertRaises(ValueError):
                self.audit(rows)
