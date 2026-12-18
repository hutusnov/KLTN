"""Compare published local summaries with November inputs. Does not replay raw probes."""
import json
import subprocess
from pathlib import Path

from scripts.score_single_node import check, read

COMMIT = "d094b85d846ee4f5ba7fd66ff23419a3a3060c22"
ROOT = Path(__file__).resolve().parents[1]


def records(name):
    ref = f"{COMMIT}:docs/sprint-8/local-lab/{name}-01.json"
    return json.loads(subprocess.check_output(["git", "show", ref], cwd=ROOT))


def audit(history, rule, model):
    ids, hashes, keys = set(), set(), set()
    for data, method in ((rule, "rule-based"), (model, "model-import")):
        expected = {"before", "after", "restored"}
        if method == "rule-based":
            expected.add("initial")
        check(data["namespaceDeleted"] and not data["independentEvaluation"]
              and not data["modelInvokedInLab"], "Wrong scope")
        check(data["measurementCount"] == 2 * len(expected), "Count mismatch")
        for case in data["cases"]:
            key = case["case"], method
            check(key[0] in ("blocked", "open") and key not in keys and case["method"] == method, "Case mismatch")
            keys.add(key)
            original, = [r for r in history["runs"] if (r["case"], r["method"]) == key]
            inputs = case["proposalInputs"]
            check(case["apiAccepted"] and case["restored"] and set(case["phases"]) == expected, "Missing phase")
            for field in ("tamSha256", "beforeSha256"):
                check(inputs[field] == original["bindings"][field], "Different inputs")
            check(case["afterSha256"] == original["bindings"]["afterSha256"], "Different patch")
            source = case["phases"]["initial"] if method == "rule-based" else original["bindings"]
            check(inputs["oamSha256"] == source["oamSha256"], "Wrong generation input")
            for phase, row in case["phases"].items():
                drift = {} if phase == "after" else original["observations"]["before"]["drift"]
                check(len(drift) == int(phase != "after") and row["drift"] == drift
                      and row["exitCode"] == int(bool(drift)), "Unexpected drift")
                s = row["summary"]
                check(s["totalRelations"] == s["fullyObservedRelations"] == 3
                      and s["match"] == 3 - len(drift) and s["untested"] == s["inconclusive"] == 0
                      and s["attemptCount"] == 18 and s["plannedProbes"] == 6, "Incomplete matrix")
                for label in ("over-permission", "under-permission"):
                    check(s[label] == list(drift.values()).count(label), "Wrong direction")
                check(row["runId"] not in ids and row["oamSha256"] not in hashes, "Duplicate observation")
                ids.add(row["runId"])
                hashes.add(row["oamSha256"])
    check(len(keys) == 4 and len(ids) == 14, "Incomplete records")
    return {"commit": COMMIT, "summaryRecords": len(ids), "rollbackChecks": len(keys),
            "developmentCases": 2, "newModelCalls": 0, "rawReplay": False}


if __name__ == "__main__":
    print(json.dumps(audit(read(ROOT / "docs/experiments/rq3-history.json"), records("rule"), records("model"))))
