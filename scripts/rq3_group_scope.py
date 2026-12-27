"""Compare saved proposals with earlier rule trials without assigning runtime credit to a model."""
from pathlib import Path
import sys
import yaml

from netpolguard.remediation.core import digest
from netpolguard.remediation.snapshot import assess, modeled_drift
from scripts.tea_patch_trial import DOCS, check, read, replay, save


# Canonical proposal digests at 00a061f93f4d35ddab39090cf69931f18f92a26a, including provenance.
FROZEN = {
    ("tea", "model"): "9e2bac81359268f7f677a554d1a90cc410f981581eeac9ed91b804e4f9ece2ec",
    ("tea", "rule"): "f1a5bacd3328888816515caba83d9d7d2fe3d81cabe1b04d33df0a255241f588",
    ("catalog", "model"): "7c3a6a8893966b45f4a02d64de8b247b9b12f8e02f3136266b004ee9d5cd867d",
    ("catalog", "rule"): "f3ac0cfe18e71572211a091ce8ba8c3be37ce28c24a52d6aeeef3e1ff3a466c9",
}


def load_frozen(trial, key, method):
    check((key, method) in FROZEN, "Unexpected comparison")
    path = trial / key / "proposal.json" if method == "model" else trial / (key + "-rule.json")
    proposal = read(path)
    check(digest(proposal) == FROZEN[key, method], "Proposal differs from review copy")
    if method == "model":
        check(yaml.safe_load((trial / key / "candidate.yaml").read_bytes()) == proposal["after"], "YAML differs")
    check(proposal["method"] == {"model": "model-import", "rule": "rule-based"}[method], "Wrong method")
    return proposal


def same_policy(previous, candidate):
    check(candidate["before"] == previous["before"], "Different failed policy")
    return previous["after"] == candidate["after"]


def compare(group, trial, history, key):
    data = group / key
    tam, oam, evidence = (read(data / (n + ".json")) for n in ("tam", "oam", "evidence"))
    old = replay(history, catalog=key == "catalog")
    summary = read(DOCS / (key + "-patch-runtime.json"))
    summary.pop("sha256", None)  # The archive digest is not a field in the runtime report.
    check(old == summary == read(history / "verified.json"), "Different historical trial")
    prior = read(history / "proposal.json")
    extra = read(history / "extra.json")
    check(tam == read(history / "tam.json") and extra["workloads"] == tam["workloads"], "Scope changed")
    results = {}
    for method in ("model", "rule"):
        proposal = load_frozen(trial, key, method)
        same = same_policy(prior, proposal)
        screen = assess(tam, oam, evidence, proposal)
        check(screen["status"] == "prepared-unverified", "Incomplete repair")
        before, after = [modeled_drift(extra, evidence, proposal["before"], proposal[k]) for k in ("before", "after")]
        check(set(before) == set(old["stages"]["reference-extra"]["drift"]), "Diagnostic mismatch")
        if same:
            check(set(after) == set(old["stages"]["fixed-extra"]["drift"]), "Historical disagreement")
        results[method] = dict(afterSha256=screen["afterSha256"], samePolicyAsEarlierTrial=same,
                               resolved=screen["resolvedAlerts"], newInside=screen["newAlerts"],
                               stillBlockedOutside=sorted(set(before) & set(after)),
                               newlyBlockedOutside=sorted(set(after) - set(before)))
    return dict(originalObservation=evidence["runId"], earlierTrial=old["run"]["commit"],
                outsideSources={r["id"]: r["source"] for r in extra["relations"]}, results=results)


if __name__ == "__main__":
    group, trial, tea, catalog, output = map(Path, sys.argv[1:])
    save(output, dict(runtimeExecuted=False, humanReviewRequired=True,
                      cases={k: compare(group, trial, path, k) for k, path in (("tea", tea), ("catalog", catalog))}))
