"""Offline policy check against one complete runtime observation."""
import hashlib
import json
import re

from ..diff import compare
from ..mutations.model import evaluate
from ..runtime.dedicated import canonical
from ..runtime.runner import to_oam
from .core import candidate, digest, require
from .verify import live_digest


def modeled_drift(tam, evidence, original, replacement):
    """Use the observed labels only when replicas agree, keeping all other policies."""
    snap = evidence["policySnapshot"]
    docs = [{"kind": "Namespace", "metadata": {"name": k, "labels": v}}
            for k, v in snap["namespaceLabels"].items()]
    for w in tam["workloads"]:
        pods = evidence["originalInventory"][w["id"]]
        require(bool(pods), "Missing replicas")
        labels = pods[0]["labels"]
        require(all(labels.get(k) == v for k, v in w["matchLabels"].items()), "Selector mismatch")
        require(all(p["namespace"] == w["namespace"] and p["labels"] == labels for p in pods), w["id"])
        docs.append({"kind": "Pod", "metadata": {"name": w["name"], "namespace": w["namespace"], "labels": labels}})
    replaced = 0
    for item in snap["policies"]:
        if all(item["metadata"][k] == original["metadata"][k] for k in ("name", "namespace")):
            observed = dict(item, kind="NetworkPolicy", apiVersion="networking.k8s.io/v1")
            require(live_digest(observed, original, original) == digest(original),
                    "Observed policy differs from input")
            docs.append(replacement)
            replaced += 1
        else:
            docs.append(dict(item, kind="NetworkPolicy"))
    require(replaced == 1, "Missing or ambiguous policy")
    observed = evaluate(docs, tam)
    return sorted(r["id"] for r in tam["relations"] if observed[r["id"]] != r["expected"])


def check_binding(tam, oam, proposal):
    expected = candidate(tam, oam, proposal["before"], proposal["targetRelationId"],
                         proposal["after"], proposal["method"], proposal["explanation"])
    if "provenance" in proposal:
        info = proposal["provenance"]
        require(expected["method"] == "model-import" and isinstance(info, dict)
                and set(info) == {"provider", "model", "digest"} and info["provider"] == "ollama-local"
                and isinstance(info["model"], str) and info["model"].strip()
                and isinstance(info["digest"], str) and re.fullmatch("(?:sha256:)?[a-f0-9]{64}", info["digest"]),
                "Invalid local model metadata")
        # The source is self-reported. Only the proposal content is checked against the observation.
        expected["provenance"] = info
    require(expected == proposal, "Proposal binding mismatch")


def assess(tam, oam, evidence, proposal):
    require(all(isinstance(x, dict) for x in (tam, oam, evidence, proposal)), "Expected object inputs")
    before, after = proposal["before"], proposal["after"]
    target = proposal["targetRelationId"]
    check_binding(tam, oam, proposal)
    require(evidence["status"] == "complete" and evidence["inventoryStable"] is True,
            "Incomplete or unstable observation")
    selection = evidence["selection"]
    ids = sorted(r["id"] for r in tam["relations"])
    require(selection["strategy"] == "full-matrix" and selection["relationIds"] == ids
            and selection["tamSha256"] == proposal["tamSha256"], "Full matrix required")
    encoded = json.dumps(canonical(evidence["policySnapshot"]), sort_keys=True).encode()
    require(hashlib.sha256(encoded).hexdigest() == evidence["policySnapshotSha256"], "Snapshot mismatch")
    config = {k: evidence["effectiveConfig"][k] for k in
              ("attempts", "timeoutSeconds", "retryIntervalSeconds", "settleSeconds")}
    require(to_oam(tam, evidence, config, relation_ids=set(ids), strategy="full-matrix") == oam,
            "OAM differs from evidence")
    measured = compare(tam, oam)["relations"]
    require(all(r["classification"] in ("match", "under-permission", "over-permission")
                for r in measured), "Inconclusive observation")
    observed = sorted(r["relationId"] for r in measured if r["classification"] != "match")
    initial = modeled_drift(tam, evidence, before, before)
    require(initial == observed and target in initial, "Cannot reproduce all observed drift")
    drift = modeled_drift(tam, evidence, before, after)
    return dict(**classify(target, initial, drift),
                runId=evidence["runId"], policySnapshotSha256=evidence["policySnapshotSha256"],
                afterSha256=proposal["afterSha256"], oamSha256=proposal["oamSha256"],
                runtimeExecuted=False, humanReviewRequired=True)


def classify(target, initial, drift):
    """Separate old and new alerts, even when the named target is resolved."""
    before, after = set(initial), set(drift)
    require(target in before, "Unknown initial drift")
    return dict(status="rejected" if after else "prepared-unverified", target=target,
                unresolved=target in after, remainingAlerts=sorted(before & after),
                resolvedAlerts=sorted(before - after), newAlerts=sorted(after - before))
