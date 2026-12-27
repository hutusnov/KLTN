"""Offline replay of the single-app TeaStore remediation run 48559125805."""
from datetime import datetime
import sys
from pathlib import Path

from netpolguard.remediation.core import policy
from netpolguard.runtime.audit import replay
from scripts.rq3_sandbox import check, digest, read, save, validate_proposal


def audit(root):
    v = root / "verified"
    job, verification = [read(folder / "verification.json") for folder in (root, v)]
    check(job["passed"] and not job["mainEvaluationEligible"] and job["case"] == "peer-mismatch", root)
    tam, proposal = read(v / "tam.json"), read(v / "proposal.json")
    validate_proposal(proposal, tam)
    check(proposal["method"] == "rule-based" and proposal["targetRelationId"] == "r010"
          and proposal["oamSha256"] == digest(read(root / "fault/oam.json"))
          and verification["candidateSha256"] == proposal["afterSha256"]
          and verification["apiAccepted"] and verification["restored"], "Proposal mismatch")
    for name, key in [("original-policy", "before"), ("post-probe-policy", "after"),
                      ("restored-policy", "before")]:
        check(digest(policy(read(v / (name + ".txt")))) == proposal[key + "Sha256"], name)
    observations = {}
    for stage in ("baseline", "fault", "verified/before", "verified/after"):
        result = replay(tam, root / stage)
        expected = {"r010": "under-permission"} if stage in ("fault", "verified/before") else {}
        check(result["drift"] == expected and result["summary"]["fullyObservedRelations"] == 21
              and result["summary"]["attemptCount"] == 63, stage)
        observations[stage] = result
    check(len({r["runId"] for r in observations.values()}) == 4, "Reused measurement")
    check(verification["restoredStateProbed"] is False and not (v / "restored").exists(), "Review rollback")
    times = {}
    for name in ("propose-rule-first", "verify"):
        cmd, = [c for c in job["commands"] if c["step"] == name]
        check(cmd["exitCode"] == 0 and cmd["elapsedSeconds"] > 0, name)
        times[name] = round(cmd["elapsedSeconds"], 3)
    span = datetime.fromisoformat(verification["finishedAt"]) - datetime.fromisoformat(verification["startedAt"])
    return dict(runtimeExecutedByAudit=False, mainEvaluationEligible=False, sourceRun="48559125805",
                commandSeconds=times, internalSeconds=round(span.total_seconds(), 3),
                restoredConfiguration=True, restoredConnectivityVerified=False, stages=observations)


if __name__ == "__main__":
    save(Path(sys.argv[2]), audit(Path(sys.argv[1])))
