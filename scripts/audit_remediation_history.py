"""Recompute six historical development checks. No model, cluster or network access."""
import argparse
import json
from datetime import datetime
from pathlib import Path

from netpolguard.diff import compare
from netpolguard.remediation.verify import replay_measurement
from netpolguard.runtime.runner import to_oam
from netpolguard.remediation.core import digest, propose_rule, validate_proposal
from scripts.score_single_node import check, read


def drift(tam, oam):
    check(oam["strategy"] == "full-matrix", "Partial matrix")
    result = compare(tam, oam)
    check(result["summary"]["fullyObservedRelations"] == len(tam["relations"]), "Coverage")
    return {r["relationId"]: r["classification"] for r in result["relations"]
            if r["classification"] != "match"}


def observe(folder, tam, expected):
    from netpolguard.runtime.audit import replay
    check(replay(tam, folder)["drift"] == expected, folder)
    check(read(folder / "tam.json") == tam, folder)
    oam = read(folder / "oam.json")
    evidence = read(folder / "evidence.json")
    check(evidence["status"] == "complete" and "run-" + evidence["runId"] == oam["metadata"]["runId"], folder)
    check(evidence["cleanup"] and all(x["deleted"] for x in evidence["cleanup"]), folder)
    check(drift(tam, oam) == expected, folder)
    saved = read(folder / "report.json")
    report = compare(tam, oam)
    check(all(report[k] == saved[k] for k in ("summary", "relations", "exitCode")), folder)
    return {"oamSha256": digest(oam), "attempts": len(oam["attempts"]),
            "matches": report["summary"]["match"], "drift": expected, "config": oam["config"]}


def verify_model(folder, proposal, tam):
    gen = read(folder / "generation.json")
    raw = read(folder / "raw-response.json")
    req = read(folder / "inference-request.json")
    prompt = json.loads(req["messages"][-1]["content"])
    check(prompt["tam"] == tam and prompt["currentPolicy"] == proposal["before"]
          and prompt["target"]["relationId"] == proposal["targetRelationId"]
          and prompt["oamSha256"] == proposal["oamSha256"], folder)
    check(gen["requestedModel"] == raw["model"] == proposal["provenance"]["model"] == "qwen3:4b"
          and gen["modelDigest"] == proposal["provenance"]["digest"], folder)
    check(gen["modelInvoked"] and raw["done"] and read(folder / "proposal.json") == proposal, folder)
    check(json.loads(raw["message"]["content"])["policy"] == proposal["after"], folder)
    return {k: gen[k] for k in ("requestedModel", "modelDigest", "wallSeconds",
                                "apiFeeUsd", "totalCostUsd", "retryCount")}


def audit(case, folder, source, method, extended):
    v = read(folder / "verification.json")
    q = read(folder / "proposal.json")
    tam = read(folder / "tam.json")
    before, after = validate_proposal(q, tam)
    check(q["method"] == method and v["candidateSha256"] == digest(after), folder)
    check(v["targetRelationId"] == q["targetRelationId"] and v["newDrift"] == []
          and v["exitCode"] == 0 and v["restoredStateProbed"] is extended, folder)
    for field in ("accepted", "apiAccepted", "targetFixed", "allIntentRestored",
                  "completeEvidence", "humanReviewRequired", "restored"):
        check(v[field] is True, (folder, field))
    steps = {x["step"]: x["exitCode"] for x in v["commands"]}
    required = {"api-validation", "apply-candidate", "probe-before", "probe-after", "restore-original"}
    if extended:
        required.add("probe-restored")
    check(required <= steps.keys() and len(steps) == len(v["commands"]), folder)
    for step, code in steps.items():
        check(code == int(step in ("probe-before", "probe-restored")), (folder, step))
    for file, policy in (("original-policy.json", before), ("api-validation.txt", after),
                         ("post-probe-policy.txt", after), ("restored-policy.txt", before)):
        obj = read(folder / file)
        check(obj["spec"] == policy["spec"] and all(obj["metadata"][k] == policy["metadata"][k]
              for k in ("namespace", "name")), file)
    target = {q["targetRelationId"]: q["targetClassification"]}
    original = read(source / "oam.json")
    check(digest(original) == q["oamSha256"] and drift(tam, original) == target, folder)
    if method == "rule-based":
        check(propose_rule(tam, original, before, q["targetRelationId"])["after"] == after, folder)
    stages = {"before": target, "after": {}}
    if extended:
        stages["restored"] = target
    runs = set()
    windows = {}
    for stage in stages:
        directory = folder / stage
        oam = read(directory / "oam.json")
        raw = read(directory / "evidence.json")
        intervals = [(datetime.fromisoformat(x["startedAt"].replace("Z", "+00:00")),
                      datetime.fromisoformat(x["endedAt"].replace("Z", "+00:00"))) for x in raw["samples"]]
        check(intervals and all(a.tzinfo and b.tzinfo and a <= b for a, b in intervals), directory)
        windows[stage] = round((max(b for _, b in intervals) - min(a for a, _ in intervals)).total_seconds(), 3)
        rebuilt = to_oam(tam, raw, oam["config"])
        check(rebuilt == oam, f"Raw observations differ at {directory}")
        replay_measurement(read(directory / "report.json"), rebuilt, tam, q, runs,
                           steps["probe-" + stage], stage)
    measurements = {key: observe(folder / key, tam, expect) for key, expect in stages.items()}
    if extended:
        for key, expect in (("baseline", {}), ("fault", target), ("clean", {})):
            measurements[key] = observe(folder.parent / key, tam, expect)
    elapsed = datetime.fromisoformat(v["finishedAt"]) - datetime.fromisoformat(v["startedAt"])
    return dict(case=case, method=method, startedAt=v["startedAt"], verificationSeconds=round(
        elapsed.total_seconds(), 3), relations=len(tam["relations"]), observations=measurements, sampleSpanSeconds=windows,
        target=target, apiAccepted=v["apiAccepted"], fixed=v["targetFixed"], newDrift=v["newDrift"],
        restoredPolicy=v["restored"], rollbackProbed=extended, humanReviewRequired=True,
        bindings={k: q[k] for k in ("beforeSha256","afterSha256","tamSha256","oamSha256")})


def pair(a, b):
    check(a["case"] == b["case"] and a["target"] == b["target"], "Target mismatch")
    for key in ("tamSha256", "beforeSha256"):
        check(a["bindings"][key] == b["bindings"][key], key)
    check(a["observations"]["before"]["oamSha256"] == b["bindings"]["oamSha256"], "Source OAM")
    return a["bindings"]["afterSha256"] == b["bindings"]["afterSha256"]


def run(reference, model, shared):
    rows, identical = [], {}
    for case in ("blocked", "open"):
        name = case + "-verified"
        a = audit(case, reference / name, reference / (case + "-observed"), "rule-based", False)
        b = audit(case, model / name, reference / name / "before", "model-import", False)
        b["generation"] = verify_model(model / (case + "-proposal"), read(model / name / "proposal.json"),
                                       read(model / name / "tam.json"))
        identical[case] = pair(a, b)
        rows.extend((a, b))
    for app in ("teastore", "online-boutique"):
        rows.append(audit(app, shared / app / "verified", shared / app / "fault", "rule-based", True))
    return dict(independentEvaluation=False, runtimeExecutedByAudit=False,
                identicalPolicyByCase=identical, runs=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("reference", "model", "shared", "output"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    result = run(args.reference, args.model, args.shared)
    with args.output.open("x", encoding="utf8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
        f.write("\n")
