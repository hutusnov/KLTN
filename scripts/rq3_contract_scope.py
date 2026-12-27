"""Test whether a known baseline is expressible under the frozen local patch contract."""
import sys
from collections import Counter
from pathlib import Path

from jsonschema import Draft202012Validator

from netpolguard.runtime.runner import to_oam
from netpolguard.remediation.core import candidate, validate_proposal
from netpolguard.remediation.local import response_schema
from netpolguard.remediation.screen import lost_declared_grants, unwanted_declared_grants
from scripts.rq3_local_replay import ROOT, check, digest, inputs, model_request, prepare, read, resource_key, save


def coverage(policy, pods):
    labels = policy["spec"]["podSelector"]["matchLabels"]
    check(pods and labels and all(p["namespace"] == policy["metadata"]["namespace"] for p in pods),
          "Missing or foreign destination")
    return sum(labels.items() <= pod["labels"].items() for pod in pods)


def assess(tam, oam, current, target, base, pods):
    errors = list(Draft202012Validator(response_schema(current)).iter_errors(
        dict(explanation="Baseline replay only", policy=base)))
    result = dict(destinationPods=len(pods), currentMatches=coverage(current, pods),
                  baselineMatches=coverage(base, pods), baselineSha256=digest(base))
    check(result["baselineMatches"] == len(pods), "Unexpected baseline destination")
    try:
        proposal = candidate(tam, oam, current, target, base, "model-import", "Baseline replay only")
    except ValueError as exc:
        check(str(exc) == "Cannot change selected destination scope" and
              [e.json_path for e in errors] == ["$.policy.spec.podSelector"] and
              result["currentMatches"] == 0, "Unexpected rejection")
        return dict(result, outcome="fixed-selector-misses-target")
    check(not errors, "Baseline not representable")
    before, after = validate_proposal(proposal, tam)
    check(not lost_declared_grants(tam, before, after) and not unwanted_declared_grants(tam, after),
          "Baseline rejected at preservation screen")
    return dict(result, outcome="baseline-expressible")


def audit(root):
    plan = prepare("small")
    manifest = read(ROOT.parent / "docs/experiments/rq3-local-inputs.json")["cases"]
    rows = []
    for item, trial in zip(manifest, inputs(root), strict=True):
        folder, row, tam, oam, current, alerts = trial
        check((item["folder"], item["case"], item["oamSha256"], item["tamSha256"]) ==
              (folder, row["case"], digest(oam), digest(tam)), "Input binding")
        case = plan["cases"][item["case"]]
        entry = dict(folder=folder, case=item["case"])
        rows.append(entry)
        if not alerts or not current:
            entry["outcome"] = "absent-policy" if alerts else "control"
            check(item["skip"] == entry["outcome"], folder)
            continue
        target, = alerts
        check(digest(current[0]) == item["beforeSha256"], folder)
        try:
            request = model_request(tam, oam, current[0], target)
        except ValueError as exc:
            check(str(exc) == "Broad or unsupported rule" and item["skip"] == "unsupported-rule", folder)
            entry["outcome"] = item["skip"]
            continue
        check(item["requestSha256"] == digest(request) and item["target"] == target, folder)
        base, = [p for p in plan["before"] if resource_key(p) == case["resource"]]
        evidence = read(root / folder / "full-matrix" / case["app"] / "evidence.json")
        check(evidence["status"] == "complete" and evidence["inventoryStable"], folder)
        check(to_oam(tam, evidence, oam["config"], relation_ids=evidence["selection"]["relationIds"],
                     strategy="full-matrix") == oam, "Evidence not bound to input OAM")
        dest, = [r["destination"] for r in tam["relations"] if r["id"] == target]
        entry.update(assess(tam, oam, current[0], target, base, evidence["originalInventory"][dest]))
    return dict(modelExecuted=False, runtimeExecuted=False, outcomes=Counter(r["outcome"] for r in rows), cases=rows)


if __name__ == "__main__":
    save(Path(sys.argv[2]), audit(Path(sys.argv[1])))
