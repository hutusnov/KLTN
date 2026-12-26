import unittest

from scripts.rq3_stage_audit import read, summarize, validate


class StageAudit(unittest.TestCase):
    def test_frozen_denominators(self):
        results = summarize()
        self.assertEqual({k: v["verified"] for k, v in results.items()},
                         dict(rule=4, gemini=4, coder=0, qwen=2, retrieval=2))
        self.assertIsNone(results["coder"]["acceptanceAmongSubmitted"])
        for row in results.values():
            self.assertEqual(row["screenedOut"] + row["submitted"], 4)
        self.assertNotEqual(results["qwen"]["patchByCase"], results["retrieval"]["patchByCase"])

    def test_missing_stage_or_wrong_patch(self):
        record = read("gemini-verified")[0]
        patch = record["verification"]["afterSha256"]
        with self.assertRaisesRegex(ValueError, "Patch mismatch"):
            validate(record, "0"*64)
        del record["verification"]["stages"]["rollback"]
        with self.assertRaisesRegex(ValueError, "Incomplete stages"):
            validate(record, patch)

    def test_new_drift_and_failed_rollback(self):
        for stage in ("patched", "rollback", "restore"):
            record = read("gemini-verified")[0]
            v = record["verification"]
            labels = v["stages"][stage]["labels"]
            labels[next(iter(labels))] = "inconclusive"
            with self.assertRaisesRegex(ValueError, stage):
                validate(record, v["afterSha256"])
