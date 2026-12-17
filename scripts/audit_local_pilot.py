"""Recheck saved pilot responses including rejected candidates. Never invoke a model or cluster."""
import argparse
from collections import Counter
import json
from pathlib import Path

import yaml

from netpolguard.mutations.model import evaluate
from netpolguard.remediation.core import candidate, digest, propose_rule
from netpolguard.remediation.screen import lost_declared_grants, unwanted_declared_grants
from scripts.score_single_node import check, read

RUNS = ("20261119-01", "20261119-02", "20261119-03", "20261119-04",
        "20261119-05", "20261119-06", "20261120-02")


def modeled_drift(tam, evidence, original, replacement):
    """Use the observed labels only when replicas agree, keeping all other policies."""
    snap = evidence["policySnapshot"]
    docs = [{"kind": "Namespace", "metadata": {"name": k, "labels": v}}
            for k, v in snap["namespaceLabels"].items()]
    for w in tam["workloads"]:
        pods = evidence["originalInventory"][w["id"]]
        labels = pods[0]["labels"]
        check(all(p["namespace"] == w["namespace"] and p["labels"] == labels for p in pods), w["id"])
        docs.append({"kind": "Pod", "metadata": {"name": w["name"], "namespace": w["namespace"], "labels": labels}})
    replaced = 0
    for item in snap["policies"]:
        if all(item["metadata"][k] == original["metadata"][k] for k in ("name", "namespace")):
            check(item["spec"] == original["spec"], "Observed policy differs from input")
            docs.append(replacement)
            replaced += 1
        else:
            docs.append(dict(item, kind="NetworkPolicy"))
    check(replaced == 1, "Missing or ambiguous policy")
    observed = evaluate(docs, tam)
    return sorted(r["id"] for r in tam["relations"] if observed[r["id"]] != r["expected"])


def screen(tam, oam, before, target, response, evidence):
    try:
        note = response["explanation"]
        check(isinstance(note, str) and len(note) <= 600, "Invalid explanation")
        proposal = candidate(tam, oam, before, target, response["policy"], "model-import", note)
    except (KeyError, ValueError, TypeError) as exc:
        return {"stage": "invalid", "error": str(exc)}
    after = proposal["after"]
    lost = lost_declared_grants(tam, before, after)
    unwanted = unwanted_declared_grants(tam, after)
    return {"stage": "rejected" if lost or unwanted else "prepared",
            "lost": lost, "unwanted": unwanted, "modeledDrift": modeled_drift(tam, evidence, before, after),
            "policyDigest": digest(after)}


def diagnose_length(tam, oam, before, target, response, evidence):
    """Isolate the policy in memory. This diagnostic cannot approve a proposal."""
    note = response.get("explanation")
    if not isinstance(note, str) or len(note) <= 600:
        return None
    result = screen(tam, oam, before, target, dict(response, explanation="Offline policy check"), evidence)
    stage = result.pop("stage")
    return {"characters": len(note), "policyScreen": stage, **result}


def audit(root, reference, verified):
    rows = []
    for stamp in RUNS:
        folder = root / ("local-remediation-" + stamp)
        saved = read(folder / "summary.json")["cases"]
        check(sorted(r["case"] for r in saved) == ["blocked", "open"], folder)
        for item in saved:
            case = item["case"]
            path = folder / (case + "-local")
            source = reference / (case + "-verified") / "before"
            tam, oam, evidence = [read(source / (k + ".json")) for k in ("tam", "oam", "evidence")]
            req, raw, gen, prompt, response = [read(path / (k + ".json")) for k in
                ("inference-request", "raw-response", "generation", "request", "response")]
            check(json.loads(req["messages"][-1]["content"]) == prompt and
                  prompt["tam"] == tam and prompt["oamSha256"] == digest(oam), path)
            check(item["local"] == gen and gen["modelInvoked"] and not gen["runtimeExecuted"]
                  and raw["done"] and req["model"] == raw["model"] == gen["requestedModel"]
                  and json.loads(raw["message"]["content"]) == response, path)
            before, target = prompt["currentPolicy"], prompt["target"]["relationId"]
            rule = propose_rule(tam, oam, before, target)
            check(rule["targetClassification"] == prompt["target"]["classification"], path)
            check(rule == read(folder / (case + "-rule.json"))["proposal"], path)
            check(modeled_drift(tam, evidence, before, before) == [target], path)
            check(not modeled_drift(tam, evidence, before, rule["after"]), path)
            prepared = gen["status"] == "prepared-unverified"
            check(prepared or gen["status"] == "failed", path)
            check(prepared == (path / "candidate.yaml").exists(), path)
            if prepared:
                check(yaml.safe_load((path / "candidate.yaml").read_text(encoding="utf8"))
                      == response["policy"] == read(path / "proposal.json")["after"], path)
            current = screen(tam, oam, before, target, response, evidence)
            diagnostic = diagnose_length(tam, oam, before, target, response, evidence)
            if diagnostic:
                check(current["stage"] == "invalid", path)
                current["lengthDiagnostic"] = diagnostic
            uploaded = verified / (case + "-proposal")
            linked = all(read(path / file) == read(uploaded / file)
                         for file in ("raw-response.json", "inference-request.json", "generation.json"))
            if linked:
                check(prepared and response["policy"] == read(verified / (case + "-verified") / "proposal.json")["after"], path)
            rows.append({"trial": stamp, "case": case, "model": gen["requestedModel"],
                         "modelDigest": gen["modelDigest"], "prompt": prompt.get("promptRevision", "initial"),
                         "context": req["options"]["num_ctx"], "responseDigest": digest(raw),
                         "seconds": gen["wallSeconds"], "originalStatus": gen["status"],
                         "matchesVerifiedRun": linked, "ruleDigest": digest(rule["after"]), "replay": current})
    passed = [r["replay"] for r in rows if r["replay"]["stage"] == "prepared"]
    return {"independentEvaluation": False, "uniquePreparedPolicies": len({r["policyDigest"] for r in passed}), "runtimeExecutedByAudit": False, "responses": len(rows),
            "savedYaml": sum(r["originalStatus"] == "prepared-unverified" for r in rows),
            "verifiedLinks": sum(r["matchesVerifiedRun"] for r in rows),
            "replayStages": dict(Counter(r["replay"]["stage"] for r in rows)), "rows": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "reference", "verified", "output"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    result = audit(args.root, args.reference, args.verified)
    with args.output.open("x", encoding="utf8") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
