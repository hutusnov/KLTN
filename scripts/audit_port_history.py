"""Reproduce the archived port-preservation check and reassess legacy UDP evidence."""
import argparse
from collections import Counter
import json
from pathlib import Path

from netpolguard.diff import compare
from netpolguard.runtime.runner import to_oam
from scripts.audit_remediation_history import audit, observe
from scripts.score_single_node import check, read


def replay(folder, legacy=False):
    tam, oam, evidence, saved = [read(folder / (k + ".json")) for k in ("tam", "oam", "evidence", "report")]
    check(evidence["status"] == "complete" and evidence["inventoryStable"] is True, folder)
    check(evidence["barrierBefore"] == evidence["barrierAfter"] and
          all(c["deleted"] for c in evidence["cleanup"]), folder)
    check(all(evidence["effectiveConfig"][k] == v for k, v in oam["config"].items()), folder)
    check(oam["strategy"] == "full-matrix" and oam["config"]["attempts"] == 3, folder)
    original = compare(tam, oam)
    check(not original["issues"] and all(saved[k] == original[k] for k in ("relations", "summary", "exitCode")), folder)
    rebuilt = to_oam(tam, evidence, oam["config"])
    check(oam["metadata"] == rebuilt["metadata"] and oam["plan"] == rebuilt["plan"], folder)
    def observations(data):
        return [{k: v for k, v in a.items() if k != "checks"} for a in data["attempts"]]
    check(observations(oam) == observations(rebuilt), folder)
    check(len(evidence["samples"]) == len(oam["attempts"]) == 3 * len(oam["plan"]), folder)
    current = compare(tam, rebuilt)
    check(not current["issues"], folder)
    missing = sum("controlEvidence" not in s for s in evidence["samples"])
    if legacy:
        check(missing == 9 and current["summary"]["inconclusive"] == 3 and
              {(p["protocol"], p["port"]) for p in oam["plan"]} == {("UDP", 9999)}, folder)
    else:
        check(not missing and oam == rebuilt and len(oam["plan"]) == 12, folder)
    return {"startedAt": evidence["runStartedAt"], "config": evidence["effectiveConfig"],
            "attempts": dict(Counter(a["outcome"] for a in oam["attempts"])),
            "missingPerAttemptControls": missing,
            "saved": {r["relationId"]: r["classification"] for r in original["relations"]},
            "recomputed": {r["relationId"]: r["classification"] for r in current["relations"]},
            "exitCode": current["exitCode"]}


def verify(root):
    folder = root / "multiport-runtime-45544745976"
    base = folder / "lab/evidence"
    case = base / "runtime/remediation-multiport"
    check((base / "runtime-exit-code").read_text().strip() == "0", base)
    verification = audit("multiport", case / "verified", case / "fault", "rule-based", False)
    tam = read(case / "verified/tam.json")
    observe(case / "baseline", tam, {})
    observe(case / "fault", tam, {"outsider-to-api": "over-permission"})
    check({(r["source"], r["destination"], r["protocol"], r["port"], r["expected"]) for r in tam["relations"]}
          == {(src, "api", "TCP", port, "deny" if src == "outsider" and port == 8080 else "allow")
              for src in ("frontend", "control", "outsider") for port in (8080, 9090)}, "Unexpected TAM")
    stages = {k: replay(case / k) for k in ("baseline", "fault", "verified/before", "verified/after")}
    bootstrap = base / "bootstrap"
    gate = read(folder / "gate-replay-20261129.json")
    check(not gate["runtimeRepeated"] and "original workflow remains failure" in gate["scope"], folder)
    return {"workflow": "45544745976", "originalWorkflowSucceeded": False, "runtimeRepeatedByAudit": False,
            "commit": gate["testedCommit"], "nodes": len(read(bootstrap / "nodes.json")["items"]),
            "kubernetes": read(bootstrap / "kubernetes-version.json")["serverVersion"]["gitVersion"],
            "cilium": next(r["chart"] for r in read(bootstrap / "helm-releases.json") if r["name"] == "cilium"),
            "multiport": stages, "verification": verification,
            "legacyUdp": replay(root / "s2-udp-20261013", legacy=True)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = verify(args.results)
    with args.output.open("x", encoding="utf8") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
