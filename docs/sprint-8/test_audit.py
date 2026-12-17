import json
import unittest
from audit import ROOT, evaluate


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.h, self.p = (json.loads((ROOT / "docs/experiments" / f"rq3-{k}.json").read_bytes())
                          for k in ("history", "pilot"))

    def test_distinct_observations(self):
        result = evaluate(self.h, self.p)
        for group in result["pilot"].values():
            self.assertFalse(group["sameInput"]["oamSha256"])

    def test_missing_run(self):
        self.h["runs"].pop()
        with self.assertRaises(ValueError):
            evaluate(self.h, self.p)

    def test_missing_observation(self):
        self.h["runs"][0]["observations"]["after"]["matches"] -= 1
        with self.assertRaises(ValueError):
            evaluate(self.h, self.p)

    def test_wrong_policy(self):
        row = next(r for r in self.p["rows"] if r["matchesVerifiedRun"])
        row["replay"]["policyDigest"] = "0"*64
        with self.assertRaises(ValueError):
            evaluate(self.h, self.p)

    def test_duplicate_response(self):
        self.p["rows"][0] = self.p["rows"][1]
        with self.assertRaises(ValueError):
            evaluate(self.h, self.p)
