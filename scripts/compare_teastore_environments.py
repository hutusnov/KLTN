"""Match a pinned TeaStore EC2 archive to the E1 summary at relation level."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

from netpolguard.diff import compare
from netpolguard.mutations.corpus import apply_mutation, digest
from netpolguard.runtime.runner import to_oam
from scripts.audit_paired_identity import identity
from scripts.audit_scale_oam import derive
from scripts.audit_scale_policies import compare as compare_policy, index
from scripts.compare_boutique_environments import CASES, FILES, ROOT, hashed
from scripts.score_single_node import check, read, verify_pairs

E1 = ROOT / "docs/eks/runs/e1-20261214144050-teastore-5.json"
FIXTURE = ROOT / "benchmarks/applications/teastore/generated"
SHA = "9a6cef08408feb2f5a24493f7e6ec509ea56e7e5676800cc44992fcd0e1ae9a4"
PREFIX = "evidence/runtime/rq-batch/experiment/"


def validate_inputs(eks, archived):
    check(eks["application"] == "teastore" and eks["diagnosticOnly"] is True, E1)
    local = {k: hashed(FIXTURE / Path(k).name, sha) for k, sha in eks["inputs"].items()}
    check(len(local) == 10 and local["inputs/profile.json"]["sourceCommit"] == eks["commit"], E1)
    common = sorted(set(local) - {"inputs/cases.json", "inputs/bundle-hashes.json"})
    check(len(common) == 8 and all(local[k] == archived[k] for k in common), "Fixture mismatch")
    check(len(archived["inputs/cases.json"]) == 9, "Extended fixture expected")
    shared = {c["id"]: c for c in local["inputs/cases.json"]}
    check(shared.keys() == CASES and len(local["inputs/cases.json"]) == 3, "Unexpected E1 cases")
    for name, case in shared.items():
        check([c for c in archived["inputs/cases.json"] if c["id"] == name] == [case], name)
    return common, shared


def observe(data, tam, policies, controls):
    ev, oam, report = data["evidence"], data["oam"], data["report"]
    check(data["tam"] == tam and ev["controlConfig"] == controls, "Input mismatch")
    check(oam["strategy"] == "full-matrix" and to_oam(tam, ev, oam["config"]) == oam, "OAM mismatch")
    compare_policy(index(policies), index(ev["policySnapshot"]["policies"]))
    pods, attempts = identity(ev, tam)
    check(verify_pairs(tam, ev, oam) == attempts == 21, "Replica mismatch")
    labels = {rid: label for rid, label, _ in derive(tam, oam, True)}
    computed = compare(tam, oam)
    check(not computed["issues"] and len(computed["relations"]) == 21 and
          all(computed[k] == report[k] for k in ("summary", "relations", "exitCode")) and
          {r["relationId"]: r["classification"] for r in report["relations"]} == labels, "Report mismatch")
    return {"drift": {k:v for k,v in labels.items() if v != "match"}, "main": attempts,
            "controls": 5 * attempts, "probePods": pods, "runId": ev["runId"], "config": ev["effectiveConfig"]}


def match_stage(ec2, eks):
    check(all(ec2[k] == eks[k] for k in ("main", "controls", "drift")), "E1 stage mismatch")


def audit(source):
    eks = read(E1)
    run = read(source / "github-run.json")
    check(run["id"] == 48738106362, "Unexpected workflow")
    artifacts = read(source / "github-artifacts.json")["artifacts"]
    check([a["digest"] for a in artifacts if a["id"] == 16498834962] == ["sha256:" + SHA], "Metadata")
    archive = source / "lab.zip"
    check(hashlib.sha256(archive.read_bytes()).hexdigest() == SHA, archive)
    with ZipFile(archive) as z:
        check(len(z.namelist()) == len(set(z.namelist())), "Duplicate archive entry")

        def get(key):
            return json.loads(z.read(PREFIX + key))

        inputs = {k: get(k) for k in eks["inputs"]}
        common, shared = validate_inputs(eks, inputs)
        tam = inputs["inputs/tam.json"]
        base = inputs["inputs/baseline.json"]["items"]
        helpers = inputs["inputs/control-policies.json"]["items"]
        summary = get("summary/summary.json")
        check(summary["status"] == "passed" and summary["diagnosticOnly"] and
              summary["baselineAccepted"], "Incomplete EC2 run")
        rows = []
        def stage(a, b, path, policies, expected):
            check(a["qualified"] and a["artifact"] == b["artifact"] == path, path)
            result = observe({k:get(f"{path}/{k}.json") for k in FILES},
                             tam, policies + helpers, inputs["inputs/controls.json"])
            check(result["drift"] == expected, path)
            match_stage(result, b)
            rows.append({"artifact": path, **result})

        check(len(summary["baselineRuns"]) == len(eks["baselines"]) == 3, "Missing baseline")
        for i, (a, b) in enumerate(zip(summary["baselineRuns"], eks["baselines"]), 1):
            stage(a, b, f"raw/baseline-{i:02d}", base, {})
        left = {c["id"]:c for c in summary["cases"]}
        right = {c["case"]:c for c in eks["cases"]}
        check(left.keys() == right.keys() == CASES and len(summary["cases"]) == len(eks["cases"]) == 3, "Case set")
        for name, spec in sorted(shared.items()):
            after = apply_mutation(base, spec["mutation"])
            check(digest(base) == spec["baselineSha256"] and digest(after) == spec["afterSha256"], name)
            expected = {k:v for k,v in spec["expected"]["labels"].items() if v != "match"}
            for key, folder in [("baselineBefore", "before"), ("mutation", "mutant"), ("baselineAfter", "restored")]:
                mutant = key == "mutation"
                stage(left[name][key], right[name][key], f"raw/{name}/{folder}",
                      after if mutant else base, expected if mutant else {})
        check(len({r["runId"] for r in rows}) == 12, "Reused run")
        return {"ec2Run": run["id"], "ec2Commit": run["head_sha"], "archiveSha256": SHA,
                "e1Summary": E1.name, "e1RawReplayed": False, "diagnosticOnly": True,
                "sourceCommit": eks["commit"], "commonInputs": common, "exactCaseMatches": sorted(shared),
                "matchedStages": len(rows), "mainPerEnvironment": sum(r["main"] for r in rows),
                "controlsPerEnvironment": sum(r["controls"] for r in rows), "ec2Stages": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = audit(args.source)
    with args.output.open("x", encoding="utf8") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
