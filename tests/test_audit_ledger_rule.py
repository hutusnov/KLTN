import unittest
from scripts.audit_ledger_rule import ORDER, advance, score


class LedgerRuleAudit(unittest.TestCase):
    def setUp(self):
        self.fault = {"a": "under-permission", "b": "match"}
        self.records = {k: dict(attempts=2, labels=self.fault.copy() if k in ("reference", "rollback")
                                else dict.fromkeys(self.fault, "match")) for k in ORDER}

    def test_clean(self):
        self.assertTrue(score(self.records, self.fault, "sha")["verifiedInTam"])

    def test_preserve_failed_patch(self):
        self.records["patched"]["labels"]["b"] = "over-permission"
        result = score(self.records, self.fault, "sha")
        self.assertFalse(result["verifiedInTam"])
        self.assertEqual(result["drift"], {"b":"over-permission"})

    def test_wrong_rollback(self):
        self.records["rollback"]["labels"]["a"] = "match"
        with self.assertRaisesRegex(ValueError, "rollback"):
            score(self.records, self.fault, "sha")

    def test_missing_observation(self):
        self.records["patched"]["labels"].pop("a")
        with self.assertRaisesRegex(ValueError, "Coverage"):
            score(self.records, self.fault, "sha")

    def test_reject_reuse_and_overlap(self):
        ids = []
        timing = dict(start=3, end=4)
        self.assertEqual(advance(2, ids, timing, "first"), 4)
        with self.assertRaisesRegex(ValueError, "Repeated"):
            advance(2, ids, timing, "first")
        with self.assertRaisesRegex(ValueError, "chronology"):
            advance(4, ids, timing, "second")
