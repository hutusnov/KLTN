"""Reconcile archived model trials against a separate TAM. No cluster calls."""
import json
import sys
import hashlib
from datetime import datetime, timezone
from pathlib import Path

from netpolguard.runtime.audit import audit_runtime
from netpolguard.documents import load_document
from netpolguard.remediation.core import digest, validate_proposal

ROOT = Path(__file__).resolve().parents[2]


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def read(path):
    return json.loads(path.read_bytes())


def check_phase(result, target, phase, count):
    expected = target if phase == "before" else {}
    require(result["exitCode"] == int(bool(expected)) and result["drift"] == expected,
            (phase, result.get("message", "unexpected classification")))
    require(result["summary"]["fullyObservedRelations"] == count and
            result["summary"]["match"] == count-len(expected), "missing evidence")


def verify(tam_path, archive):
    history = read(ROOT/"docs/experiments/rq3-history.json")
    tam = load_document(tam_path)
    result = {"checkedAt": datetime.now(timezone.utc).isoformat(), "runtimeExecuted":False,
              "modelExecuted":False, "independentEvaluation":False, "cases":{}}
    ids = set()
    for case in ("blocked", "open"):
        ref, = [r for r in history["runs"] if r["case"] == case and r["method"] == "model-import"]
        folder = archive/(case+"-verified")
        proposal = read(folder/"proposal.json")
        before, after = validate_proposal(proposal, tam)
        require(proposal["method"] == "model-import" and all(proposal[k] == v for k,v in
                ref["bindings"].items()), "proposal origin")
        require({proposal["targetRelationId"]: proposal["targetClassification"]} == ref["target"], "target")
        v = read(folder/"verification.json")
        require(v["candidateSha256"] == digest(after) and v["startedAt"] == ref["startedAt"]
                and v["targetRelationId"] == proposal["targetRelationId"], "verification origin")
        require(all(v[k] is True for k in ("accepted","apiAccepted","completeEvidence","restored",
                    "targetFixed","allIntentRestored","humanReviewRequired")) and v["newDrift"] == []
                and v["restoredStateProbed"] is False, "historical verification")
        paths = ["proposal.json", "verification.json"]
        rec = dict(startedAt=v["startedAt"], restoredStateProbed=v["restoredStateProbed"],
                   apiAccepted=v["apiAccepted"], candidateSha256=digest(after))
        for phase in ("before","after"):
            p = folder/phase
            audit = audit_runtime(tam_path, p)
            check_phase(audit,ref["target"],phase,len(tam["relations"]))
            obs = ref["observations"][phase]
            require(digest(read(p/"oam.json")) == obs["oamSha256"] and
                    audit["summary"]["attemptCount"] == obs["attempts"], "observations")
            require(audit["runId"] not in ids, "duplicate run")
            ids.add(audit["runId"])
            rec[phase] = audit
            paths.extend(f"{phase}/{name}.json" for name in ("tam","oam","evidence","report"))
        rec["sha256"] = {path:hashlib.sha256((folder/path).read_bytes()).hexdigest() for path in paths}
        result["cases"][case] = rec
    return result


if __name__ == "__main__":
    tam, archive, out = map(Path, sys.argv[1:])
    data = verify(tam, archive)
    with out.open("x",encoding="utf8") as f:
        json.dump(data,f,indent=2)
        f.write("\n")
