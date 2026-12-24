import unittest

from scripts.ledger_outcomes import read, report, verified


class Outcomes(unittest.TestCase):
    def test_static_only(self):
        rows = report()
        self.assertEqual(len(rows), 8)
        self.assertEqual(sum(r["verifiedRuntime"] is True for r in rows), 3)
        self.assertEqual(sum(r["verifiedRuntime"] is None for r in rows), 5)
        rejected = [r for r in rows if r["targetResolvedStatic"] and not r["cleanStatic"]]
        self.assertEqual({(r["case"], r["method"]) for r in rejected},
                         {("port-union", "retrieval"), ("peer-intersection", "focus")})

    def test_inconsistent_runtime(self):
        for stage in ("reference", "rollback", "patched", "restore"):
            with self.subTest(stage=stage), self.assertRaises(ValueError):
                data = read("retrieval-wsl")["verification"]
                data["stages"][stage]["labels"]["publisher-vault-8112"] = "inconclusive"
                verified(data, "publisher-vault-8112")
