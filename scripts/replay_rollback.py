"""Recheck archived rollback observations against current verification criteria."""
import argparse
import json
from pathlib import Path

from netpolguard.remediation.core import digest, policy
from netpolguard.remediation.verify import check_measurement, classifications, verdict
from netpolguard.runtime.runner import to_oam
from scripts.audit_remediation_history import audit, check, read


def other_policies(folder, phase, target):
    items = read(folder / ("other-policies-" + phase + ".txt"))["items"]
    result = {p["metadata"]["name"]: digest(p["spec"]) for p in items}
    check(len(result) == len(items) and target in result, phase)
    del result[target]
    return result


def verify_history(root, app):
    folder = root / app / "verified"
    history = audit(app, folder, folder.parent / "fault", "rule-based", True)
    proposal = read(folder / "proposal.json")
    tam = read(folder / "tam.json")
    steps = {x["step"]: x["exitCode"] for x in read(folder / "verification.json")["commands"]}
    original = read(folder / "original-policy.json")
    applied = read(folder / "apply-candidate.txt")
    measured = read(folder / "post-probe-policy.txt")
    check(original["metadata"]["uid"] == applied["metadata"]["uid"] == measured["metadata"]["uid"]
          and applied["metadata"]["resourceVersion"]
          and applied["metadata"]["resourceVersion"] == measured["metadata"]["resourceVersion"]
          and digest(policy(applied)) == digest(policy(measured)) == proposal["afterSha256"],
          "Candidate changed during measurement")
    restored = read(folder / "restored-policy.txt")
    final = read(folder / "post-restore-probe-policy.txt")
    check(original["metadata"]["uid"] == restored["metadata"]["uid"] == final["metadata"]["uid"]
          and restored["metadata"]["resourceVersion"] == final["metadata"]["resourceVersion"]
          and digest(policy(final)) == proposal["beforeSha256"], "Policy changed on rollback")
    peers = [other_policies(folder, phase, original["metadata"]["name"])
             for phase in ("before", "after", "restored")]
    check(peers[0] == peers[1] == peers[2], "Other policies changed")
    reports, runs, attempts = {}, set(), {}
    for phase in ("before", "after", "restored"):
        stage = folder / phase
        report = read(stage / "report.json")
        check_measurement(report, tam, proposal, runs, steps["probe-" + phase], phase)
        oam = read(stage / "oam.json")
        evidence = read(stage / "evidence.json")
        check(report["runId"] == oam["metadata"]["runId"] and evidence["inventoryStable"] is True
              and to_oam(tam, evidence, oam["config"]) == oam, "Observation mismatch")
        reports[phase] = report
        attempts[phase] = len(oam["attempts"])
    result = verdict(reports["before"], reports["after"], proposal["targetRelationId"])
    check(result["completeEvidence"] and result["targetFixed"] and not result["newDrift"]
          and result["allIntentRestored"], "Patch result mismatch")
    check(classifications(reports["before"]) == classifications(reports["restored"]), "Rollback mismatch")
    return dict(application=app, method=history["method"], target=history["target"], attempts=attempts,
                relations=history["relations"], distinctRuns=len(runs), unchangedOtherPolicies=len(peers[0]),
                candidateVersionStable=True, restoredStateMatches=True, **result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rows = [verify_history(args.source, app) for app in ("teastore", "online-boutique")]
    with args.output.open("x", encoding="utf8", newline="") as f:
        json.dump(dict(runtimeExecutedByAudit=False, independentEvaluation=False, runs=rows), f, indent=2)
        f.write("\n")
