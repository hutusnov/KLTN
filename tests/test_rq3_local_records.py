import unittest
from scripts.check_rq3_local_records import ROOT, audit, read


class RecordsTests(unittest.TestCase):
    def test_four_rollbacks_and_invalid_summaries(self):
        history = read(ROOT / "docs/experiments/rq3-history.json")
        rule, model = groups = [
            dict(namespaceDeleted=True, independentEvaluation=False, modelInvokedInLab=False,
                 measurementCount=n, cases=[]) for n in (8, 6)]
        for row in history["runs"]:
            if row["case"] not in ("blocked", "open"):
                continue
            group = rule if row["method"] == "rule-based" else model
            stages = ["before", "after", "restored"] + (["initial"] if group is rule else [])
            case = dict(case=row["case"], method=row["method"], proposalInputs=row["bindings"],
                        afterSha256=row["bindings"]["afterSha256"], apiAccepted=True, restored=True, phases={})
            group["cases"].append(case)
            for stage in stages:
                uid = row["bindings"]["oamSha256"] if stage == "initial" else str((stage, row["case"], row["method"]))
                drift = {} if stage == "after" else row["observations"]["before"]["drift"]
                case["phases"][stage] = dict(runId=uid, oamSha256=uid, drift=drift, exitCode=len(drift),
                    summary={"totalRelations": 3, "fullyObservedRelations": 3, "match": 3-len(drift),
                             "untested": 0, "inconclusive": 0, "attemptCount": 18, "plannedProbes": 6,
                             **{k: list(drift.values()).count(k) for k in ("over-permission", "under-permission")}})
        self.assertEqual(audit(history, *groups)["summaryRecords"], 14)
        stages = model["cases"][0]["phases"]
        stages["restored"]["runId"] = stages["after"]["runId"]
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            audit(history, *groups)
        del stages["restored"]
        with self.assertRaisesRegex(ValueError, "Missing phase"):
            audit(history, *groups)
