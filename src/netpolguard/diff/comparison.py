from collections import Counter, defaultdict

from ..oam import validate_oam


def _observation(probe, attempts, config):
    if len(attempts) != config["attempts"]:
        return "indeterminate", "incomplete_attempts"
    outcomes = set()
    for attempt in attempts:
        if not all(attempt["checks"].values()):
            outcomes.add("indeterminate")
        elif attempt["outcome"] in ("connected", "response"):
            outcomes.add("allow")
        elif attempt["outcome"] == "timeout" and probe["protocol"] == "TCP":
            outcomes.add("deny")
        else:
            outcomes.add("indeterminate")
    if outcomes == {"allow"}:
        return "allow", "consistent_success"
    if outcomes == {"deny"}:
        return "deny", "controlled_tcp_timeout"
    return "indeterminate", "mixed_or_unqualified_results"


def compare(tam, oam):
    """Validate both documents, then compare all TAM relations, including untested ones."""
    issues = validate_oam(oam, tam)
    if issues:
        return {"status": "invalid", "exitCode": 2, "issues": [i.to_dict() for i in issues]}
    attempts = defaultdict(list)
    for attempt in oam["attempts"]:
        attempts[attempt["probeId"]].append(attempt)
    planned = defaultdict(list)
    for probe in oam["plan"]:
        planned[probe["relationId"]].append(probe)
    results = []
    for relation in sorted(tam["relations"], key=lambda r: r["id"]):
        details = []
        for probe in sorted(planned[relation["id"]], key=lambda p: p["id"]):
            observed, reason = _observation(probe, attempts[probe["id"]], oam["config"])
            details.append({"probeId": probe["id"], "source": probe["source"],
                            "destination": probe["destination"], "observed": observed, "reason": reason,
                            "attempts": sorted(attempts[probe["id"]], key=lambda a: a["number"])})
        observed = {p["observed"] for p in details}
        opposite = "deny" if relation["expected"] == "allow" else "allow"
        if opposite in observed:
            status = "under-permission" if opposite == "deny" else "over-permission"
        elif not details:
            status = "untested"
        elif "indeterminate" in observed:
            status = "inconclusive"
        else:
            status = "match"
        results.append({"relationId": relation["id"], "source": relation["source"],
                        "destination": relation["destination"], "port": relation["port"],
                        "protocol": relation["protocol"], "expected": relation["expected"],
                        "classification": status, "probes": details})
    counts = Counter(r["classification"] for r in results)
    drift = counts["under-permission"] + counts["over-permission"]
    incomplete = counts["untested"] + counts["inconclusive"]
    status, code = ("drift", 1) if drift else (("inconclusive", 3) if incomplete else ("pass", 0))
    complete = sum(bool(r["probes"]) and all(p["observed"] != "indeterminate" for p in r["probes"]) for r in results)
    return {"status": status, "exitCode": code, "runId": oam["metadata"]["runId"],
            "tamSha256": oam["metadata"]["tamSha256"], "strategy": oam["strategy"],
            "validationScope": "declared-plan-offline", "issues": [],
            "summary": {"totalRelations": len(results), "fullyObservedRelations": complete,
                        "coverage": complete / len(results), "plannedProbes": len(oam["plan"]),
                        "attemptCount": len(oam["attempts"]),
                        **{k: counts[k] for k in ("match", "over-permission", "under-permission", "untested", "inconclusive")}},
            "relations": results}


def render_markdown(report, *, evidence=None):
    # Escape user-provided error messages before embedding in a Markdown table.
    def cell(value):
        return str(value).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("|", "&#124;").replace("\n", " ").replace("\r", " ")
    lines = ["# NetPolGuard TAM/OAM report", ""]
    runtime = report.get("executionMode") == "runtime"
    if runtime:
        code = report["orchestration"]["exitCode"]
        samples = "yes" if report["runtimeExecuted"] else "no"
        lines += [f"Probe command: **{cell(report['runtimeStatus'])}** (exit code: {code}).",
                  "", f"Runtime samples recorded: {samples}.",
                  "", f"Connectivity comparison: **{report['status']}** (code: {report['exitCode']}).", ""]
        if evidence is not None:
            gaps = evidence.get("policyScope", {})
            if any(gaps.values()):
                lines += ["**Scope warning:** NetworkPolicies differ or could not be compared with the after snapshot.", ""]
                for key, title in (("onlyInCluster", "Only in cluster"), ("onlyInManifest", "Only in manifest"),
                                   ("changed", "Different specification"), ("uncompared", "Unable to compare")):
                    if gaps.get(key):
                        lines.append(title + ": " + ", ".join(map(cell, gaps[key])))
                lines += ["", "Review the snapshot and rerun the full matrix. This is not a connectivity verdict.", ""]
            missing = evidence.get("liveScope", {}).get("missing", [])
            if missing:
                lines += ["Pod labels indicate additional relations to test: " + ", ".join(map(cell, missing)),
                          "", "Rerun the full matrix. This scope warning does not establish drift.", ""]
            elif evidence.get("reason") == "empty-logical-plan":
                lines += ["The plan selected no relations. Connectivity was not measured.", ""]
    else:
        lines += [f"Status: **{report['status']}**; exit code: {report['exitCode']}.", ""]
    if report["issues"]:
        lines += ["| Path | Code | Message |", "|---|---|---|"]
        lines += ["| " + " | ".join(cell(i[k]) for k in ("path", "code", "message")) + " |" for i in report["issues"]]
    else:
        s = report["summary"]
        scope = "runtime probe plan" if runtime else "declared plan, offline validation"
        lines += [f"Coverage: {s['fullyObservedRelations']}/{s['totalRelations']} relations. Scope: {scope}.", "",
                  "| Relation | Expected | Classification |", "|---|---|---|"]
        lines += [f"| {cell(r['relationId'])} | {r['expected']} | {r['classification']} |" for r in report["relations"]]
        lines += ["", "Untested/inconclusive is not a successful connectivity check. See JSON and OAM for per-attempt evidence."]
    return "\n".join(lines) + "\n"
