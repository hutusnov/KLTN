"""Recheck the six runtime measurements of a completed isolated rule trial."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.bind_rq3_sandbox import bind, check_snapshots, replay
from scripts.rq3_sandbox import DOCS, read, check, digest, resource_key, validate_proposal


def audit(root, name):
    folder = root / "input" / name
    row, = [r for r in read(DOCS / "rq3-sandbox.json")["cases"] if r["folder"] == name]
    tam, controls, base, fault, restore = [read(folder / (k + ".json"))
                                          for k in ("tam", "controls", "base", "fault", "restore")]
    check(restore in base["items"] and resource_key(restore) == resource_key(fault), "Restore mismatch")
    verify = root / "verify"
    proposal = read(root / "proposal.json")
    with TemporaryDirectory() as tmp:
        output = Path(tmp) / "proposal.json"
        bind(folder, root / "base", root / "fault", output)
        check(read(output) == proposal == read(verify / "proposal.json"), "Proposal mismatch")
    before, after = validate_proposal(proposal, tam)
    check(before == fault and digest(after) == row["candidate"], "Candidate mismatch")
    verdict = read(verify / "verification.json")
    check(all(verdict[k] is True for k in ("apiAccepted", "accepted", "restored", "restoredStateProbed",
                                          "restoredStateMatches", "allIntentRestored", "targetFixed",
                                          "completeEvidence", "humanReviewRequired"))
          and not verdict["newDrift"] and verdict["candidateSha256"] == row["candidate"]
          and verdict["exitCode"] == 0, "Incomplete verification")
    commands = [c for c in verdict["commands"] if c["step"] == "api-validation"]
    check(len(commands) == 1 and commands[0]["exitCode"] == 0, "Missing API validation")
    snapshots = {}
    results = {}
    app = row["case"].split("/")[0]
    for stage in ("base", "fault", "verify/before", "verify/after", "verify/restored", "final"):
        path = root / stage
        result = replay(tam, path)
        data = read(path / "evidence.json")
        snapshots[stage] = data
        expected = row["observed"] if stage in ("fault", "verify/before", "verify/restored") else {}
        check({app + "/" + k: v for k, v in result["drift"].items()} == expected
              and result["exitCode"] == int(bool(expected)) and data["effectiveConfig"]["attempts"] == 3, stage)
        if stage.startswith("verify/"):
            check(result["runId"] == verdict["rawReplays"][path.name], stage)
        results[stage] = dict(runId=result["runId"], drift=result["drift"], attempts=len(data["samples"]))
    check(len({v["runId"] for v in results.values()}) == 6, "Reused measurement")
    for stage in ("fault", "verify/before", "verify/restored"):
        check_snapshots(row, base["items"], controls, fault, snapshots["base"], snapshots[stage])
    check_snapshots(row, base["items"], controls, fault, snapshots["final"], snapshots["fault"])
    fixed = [after if resource_key(x) == resource_key(fault) else x for x in base["items"]]
    check_snapshots(dict(row, base=digest(fixed)), fixed, controls, fault,
                    snapshots["verify/after"], snapshots["fault"])
    return dict(case=row["case"], candidate=row["candidate"], stages=results, mainEvaluationEligible=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("case")
    args = parser.parse_args()
    print(json.dumps(audit(args.root, args.case), indent=2))
