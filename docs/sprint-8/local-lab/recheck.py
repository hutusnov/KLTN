"""Audit independent phases of a local remediation lab. Writes summaries only."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from netpolguard.documents import load_document
from netpolguard.remediation.core import digest, policy, propose_rule, validate_proposal
from netpolguard.runtime.audit import audit_runtime
from scripts.audit_remediation_history import verify_model
from scripts.replay_rollback import other_policies

CASES = {"blocked": {"frontend-to-api":"under-permission"},
         "open": {"outsider-to-api":"over-permission"}}


def require(ok, detail):
    if not ok:
        raise ValueError(str(detail))


def read(path):
    return json.loads(path.read_bytes())


def phase_check(item, expected, seen):
    require(item["exitCode"] == int(bool(expected)) and item.get("drift") == expected, item)
    require(item["runId"] not in seen, "run ID reused")
    seen.add(item["runId"])
    summary = item["summary"]
    require(summary["totalRelations"] == summary["fullyObservedRelations"] == 3 and
            summary["plannedProbes"] == 6 and summary["attemptCount"] == 18 and
            summary["match"] == 3-len(expected) and summary["inconclusive"] == 0,
            "missing evidence or changed workload scale")


def check_snapshot(evidence, expected, identity):
    # The live cluster can host unrelated applications. Bind only the sandbox.
    target = expected["metadata"]
    items = [item for item in evidence["policySnapshot"]["policies"]
             if item["metadata"]["namespace"] == target["namespace"]]
    require(len(items)==2 and {i["metadata"]["name"] for i in items} ==
            {target["name"], "npg-sentinel-ingress"}, "unexpected sandbox policies")
    obj, = [i for i in items if i["metadata"]["name"]==target["name"]]
    require(obj["spec"]==expected["spec"] and all(obj["metadata"][k] == identity[k]
            for k in ("uid","resourceVersion")), "policy changed during observation")
    require(len(evidence["inventory"]["api"]) == 2 and
            len(evidence["sourceMapping"]) == 3, "unexpected scale")
    require(len(evidence["samples"]) == 18, "attempt count")
    count = 0
    for sample in evidence["samples"]:
        ctr = sample["controlEvidence"]
        for key, kinds in (("before",["listener","network-allow","network-deny"]),
                           ("after",["listener","network-allow"])):
            require(sorted(r["kind"] for r in ctr[key]) == kinds and
                    all(r["healthy"] is True for r in ctr[key]), "incomplete control")
            count += len(ctr[key])
    return dict(startedAt=evidence["runStartedAt"], durationSeconds=evidence["totalDurationSeconds"],
                probeWindowSeconds=evidence["stageSeconds"]["probeWindow"],
                controls=count, policyVersion=identity["resourceVersion"])


def inspect_case(root, case, tam_path, method, seen):
    path = root/(case+"-verified")
    tam = load_document(tam_path)
    proposal = read(path/"proposal.json")
    old, new = validate_proposal(proposal,tam)
    require(proposal["method"] == method and
            {proposal["targetRelationId"]:proposal["targetClassification"]} == CASES[case], case)
    require(policy(load_document(tam_path.parent/(case+".yaml"))) == old, "fault differs")
    require(read(path/"controls.json") == read(tam_path.parent/"controls.json"), "controls")
    v = read(path/"verification.json")
    require(v["exitCode"] == 0 and v["status"] == "verified-suggestion" and
            v["newDrift"] == [] and v["candidateSha256"] == digest(new) and
            v["targetRelationId"] == proposal["targetRelationId"], case)
    require(all(v[key] is True for key in ("apiAccepted","completeEvidence","restored",
            "restoredStateProbed","restoredStateMatches","targetFixed","allIntentRestored",
            "humanReviewRequired","accepted")), "verification incomplete")
    steps = {row["step"]: row["exitCode"] for row in v["commands"]}
    require(len(steps) == len(v["commands"]) and
            {"api-validation","apply-candidate","restore-original","probe-before",
             "probe-after","probe-restored"} <= steps.keys() and
            all(rc == int(name in ("probe-before","probe-restored")) for name,rc in steps.items()),
            "verification commands")
    versions = {}
    for f, expected in (("original-policy.json",old),("api-validation.txt",new),
                        ("apply-candidate.txt",new),("post-probe-policy.txt",new),
                        ("restored-policy.txt",old)):
        actual = read(path/f)
        require(policy(actual) == expected, f)
        versions[f] = actual["metadata"]
    require(len({m["uid"] for m in versions.values()}) == 1, "resource replaced")
    require(versions["apply-candidate.txt"]["resourceVersion"] ==
            versions["post-probe-policy.txt"]["resourceVersion"], "candidate changed")
    peers = [other_policies(path,p,old["metadata"]["name"]) for p in ("before","after","restored")]
    require(peers[0] == peers[1] == peers[2], "other policies changed")
    runs = {}
    def observe(name, directory, expected):
        audited = audit_runtime(tam_path, directory)
        phase_check(audited,expected,seen)
        oam = read(directory/"oam.json")
        require(oam["config"]["attempts"] == 3, "trial count")
        runs[name] = dict(runId=audited["runId"], oamSha256=digest(oam), config=oam["config"],
                          drift=audited["drift"],summary=audited["summary"],exitCode=audited["exitCode"])
        identity = versions[{"initial":"original-policy.json","before":"original-policy.json",
                             "after":"apply-candidate.txt","restored":"restored-policy.txt"}[name]]
        runs[name].update(check_snapshot(read(directory/"evidence.json"),
                                         new if name=="after" else old,identity))
        return oam
    if method == "model-import":
        frozen = ROOT/"examples/runtime/model-proposals"/case
        verify_model(frozen,proposal,tam)
    else:
        oam = observe("initial",root/(case+"-observed"),CASES[case])
        require(digest(oam) == proposal["oamSha256"] and
                propose_rule(tam,oam,old,proposal["targetRelationId"])["after"] == new,
                "rule input mismatch")
    for stage in ("before","after","restored"):
        observe(stage,path/stage,{} if stage=="after" else CASES[case])
    return dict(case=case,method=method,startedAt=v["startedAt"],finishedAt=v["finishedAt"],
                proposalInputs={k:proposal[k] for k in ("tamSha256","oamSha256","beforeSha256")},
                afterSha256=digest(new),apiAccepted=v["apiAccepted"],restored=v["restored"],
                phases=runs)


def audit(tam, root, method):
    top = read(root/"verification.json")
    require(top["passed"] is True and top["namespaceDeleted"] is True and
            not top.get("reviewErrors"), "lab not complete")
    seen = set()
    rows = [inspect_case(root, case, tam, method,seen) for case in CASES]
    files = {f.relative_to(root).as_posix():hashlib.sha256(f.read_bytes()).hexdigest()
             for f in sorted(root.rglob("*")) if f.is_file()}
    return dict(checkedAt=datetime.now(timezone.utc).isoformat(),independentEvaluation=False,
                modelInvokedInLab=False,namespaceDeleted=True,source=root.name,
                measurementCount=len(seen),cases=rows,rawSha256=files)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("tam",type=Path)
    parser.add_argument("root",type=Path)
    parser.add_argument("method",choices=["rule-based","model-import"])
    parser.add_argument("output",type=Path)
    args = parser.parse_args()
    data = audit(args.tam,args.root,args.method)
    with args.output.open("x",encoding="utf-8") as f:
        json.dump(data,f,indent=2)
        f.write("\n")
