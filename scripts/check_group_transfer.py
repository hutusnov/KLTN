"""Dry check of archived proposal applicability to a second observation. Never applies a policy."""
from pathlib import Path
import sys

from netpolguard.remediation.core import candidate, digest
from netpolguard.remediation.snapshot import assess
from scripts.rq3_group_scope import load_frozen, FROZEN
from scripts.tea_patch_trial import DOCS, read, save, check, prepare


def check_transfer(proposal, original, new, expected):
    tam, oam, evidence = original
    other_tam, other_oam, other_evidence = new
    check(tam == other_tam and evidence["runId"] != other_evidence["runId"]
          and digest(oam) != digest(other_oam), "Require separate observations on the same TAM")
    first = assess(tam, oam, evidence, proposal)
    # Rebuild only the wrapper for static screening. The old proposal is immutable.
    wrapper = candidate(tam, other_oam, proposal["before"], proposal["targetRelationId"],
                        proposal["after"], proposal["method"], proposal["explanation"])
    if "provenance" in proposal:
        wrapper["provenance"] = proposal["provenance"]
    second = assess(tam, other_oam, other_evidence, wrapper)
    for screen in (first, second):
        check(screen["status"] == "prepared-unverified" and screen["resolvedAlerts"] == expected
              and screen["afterSha256"] == proposal["afterSha256"], "Changed alerts or patch")
    return dict(original=first["runId"], separate=second["runId"], proposalDigest=digest(proposal),
                policyDigest=second["afterSha256"], reproducedAlerts=expected)


def observations(folder):
    return tuple(read(folder / (name + ".json")) for name in ("tam", "oam", "evidence"))


def stage_snapshot(snapshot, proposal, expected_name):
    """Replace a single reviewed policy in memory. No cluster operations."""
    before, after = proposal["before"], proposal["after"]
    check(before["kind"] == after["kind"] == "NetworkPolicy"
          and before["metadata"]["name"] == expected_name
          and before["metadata"] == after["metadata"]
          and before["apiVersion"] == after["apiVersion"], "Changed policy identity")
    check(digest(after) == proposal["afterSha256"] and before != after, "Invalid policy delta")
    items = list(snapshot["items"])
    matches = [i for i, obj in enumerate(items) if obj["kind"] == "NetworkPolicy"
               and obj["metadata"]["name"] == expected_name
               and obj["metadata"].get("namespace") == before["metadata"].get("namespace")]
    check(len(matches) == 1 and items[matches[0]] == before, "Ambiguous or stale policy")
    items[matches[0]] = after
    return dict(snapshot, items=items)


def audit(group, trial, tea, catalog):
    rows = {}
    for key, method in FROZEN:
        original = observations(group / key)
        history = tea if key == "tea" else catalog
        new = observations(history / "reference/synthetic")
        meta = read(DOCS / "rq3-paired-v1.json")["inputs"][key]
        check(original[2]["runId"] == meta["runId"] and digest(original[2]) == meta["digests"]["evidence"],
              "Different original evidence")
        proposal = load_frozen(trial, key, method)
        result = check_transfer(proposal, original, new, meta["alerts"])
        files, sequence = prepare(key == "catalog")
        check(files["tam"] == original[0], "Trial TAM changed")
        target = "teastore-recommender" if key == "tea" else "productcatalogservice"
        patched = stage_snapshot(files["after"], proposal, "app-" + target)
        rows[key + "/" + method] = dict(result, failedSnapshot=digest(files["after"]),
                                        stagedSnapshot=digest(patched), stages=[s["stage"] for s in sequence])
    return dict(runtimeExecuted=False, approvalGranted=False, comparisons=rows)


if __name__ == "__main__":
    group, trial, tea, catalog, output = map(Path, sys.argv[1:])
    save(output, audit(group, trial, tea, catalog))
