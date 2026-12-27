import unittest

from scripts.rq3_retained_rules import DOCS, read, retained


class RetainedTests(unittest.TestCase):
    def test_only_fault_rules_preserved_verbatim(self):
        def policy(*rules, selector="api"):
            return {"spec": {"podSelector": selector, "ingress": list(rules)}}

        ok, bad, new = [{"ports": [{"port": port}]} for port in (80, 81, 82)]
        self.assertEqual(retained(policy(ok), policy(ok, bad), policy(new, bad, ok)), [bad])
        self.assertEqual(retained(policy(ok), policy(bad), policy(ok)), [])
        with self.assertRaisesRegex(ValueError, "scope"):
            retained(policy(ok), policy(bad), policy(bad, selector="db"))

    def test_retained_rules_do_not_imply_additional_access(self):
        rows = read(DOCS / "rq3-retained.json")
        self.assertEqual(len(rows), 10)
        kept = [v for v in rows.values() if v["retainedRules"]]
        self.assertEqual(len(kept), 6)
        self.assertEqual(sorted(v["remainingExtra"] for v in kept), [0, 0, 6, 6, 11, 11])
        self.assertFalse(any(v["newExtra"] for v in rows.values()))
