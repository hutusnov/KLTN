"""Replay six-step evidence before preparing a local GitHub review. No network calls."""
import argparse
from pathlib import Path

from netpolguard.remediation.suggestion import prepare
from netpolguard.remediation.verify import verdict, qualified, classifications
from scripts.verify_gemini import main as replay, PINS, read, digest, check, save, ROOT


def verified(root, case):
    record, = [r for r in read(ROOT / "docs/experiments/gemini-verified.json") if r["case"] == case]
    replay("audit", case, root, record["commit"])
    audit = read(root / "audit.json")
    check(all(audit[k] == record[k] for k in ("runIds", "verification", "commit", "case")), "Other run")
    v = audit["verification"]
    proposal, tam = read(root / "proposal.json"), read(root / "tam.json")
    target = proposal["targetRelationId"]
    check(v["apiAccepted"] and v["verifiedInTam"] and v["humanReviewRequired"]
          and target == PINS[case]["target"] and v["afterSha256"] == PINS[case]["patch"], "Verification")
    reports = {s: read(root / s / "synthetic/report.json") for s in v["stages"]}
    check(all(qualified(r) for r in reports.values()), "Incomplete measurement")
    before, after = reports["reference"], reports["patched"]
    result = verdict(before, after, target)
    check(result["targetFixed"] and result["completeEvidence"] and result["allIntentRestored"]
          and not result["newDrift"] and after["exitCode"] == 0, "Unresolved drift")
    check(classifications(before)[target] in ("under-permission", "over-permission")
          and classifications(before) == classifications(reports["rollback"])
          and classifications(reports["restore"]) == classifications(reports["baseline"]), "Rollback")
    result.update(status="verified-suggestion", accepted=True, apiAccepted=v["apiAccepted"],
                  humanReviewRequired=True, restored=True, restoredStateProbed=True, restoredStateMatches=True,
                  proposalSha256=digest(proposal), candidateSha256=v["afterSha256"],
                  tamSha256=proposal["tamSha256"], targetRelationId=target, exitCode=after["exitCode"],
                  trialCommit=record["commit"], runIds=audit["runIds"], case=case)
    return tam, proposal, result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trial", type=Path)
    parser.add_argument("case", choices=PINS)
    parser.add_argument("commit")
    parser.add_argument("policy")
    parser.add_argument("output", type=Path)
    parser.add_argument('--base', help='Base commit for inline review')
    args = parser.parse_args()
    evidence = verified(args.trial, args.case)
    prepare(args.commit, args.policy, *evidence, args.output, base=args.base)
    save(args.output / "evidence.json", evidence[2])
