"""Compare saved reports without launching a cluster or rewriting evidence."""

import json
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def result(path):
    report = json.loads(path.read_bytes())
    evidence = json.loads((path.parent / "evidence.json").read_bytes())
    require(evidence["status"] == "complete", "Incomplete run")
    require(evidence["inventoryStable"] is True, "Workload inventory changed")
    require(evidence["cleanup"] and all(row["deleted"] for row in evidence["cleanup"]),
            "Probe cleanup incomplete")
    require(report.get("runtimeExecuted") is True, "Expected a live measurement")
    require(report["exitCode"] in (0, 1), "Expected conclusive pass or drift")
    require(
        report["orchestration"]["exitCode"] == report["exitCode"],
        "Orchestration failure",
    )
    require(report["summary"]["inconclusive"] == 0, "Inconclusive observation")
    require(
        report["summary"]["fullyObservedRelations"] + report["summary"]["untested"]
        == report["summary"]["totalRelations"],
        "Missing relations",
    )
    plan = json.loads((path.parent / "logical-plan.json").read_bytes())
    oam = json.loads((path.parent / "oam.json").read_bytes())
    require(
        report["tamSha256"] == oam["metadata"]["tamSha256"] == plan["tamSha256"],
        "TAM mismatch",
    )
    require(
        report["strategy"] == oam["strategy"] == plan["strategy"], "Strategy mismatch"
    )
    require(
        len(oam["attempts"]) == report["summary"]["attemptCount"],
        "Attempt count mismatch",
    )
    relations = {}
    for r in report["relations"]:
        probes = Counter()
        for probe in r["probes"]:
            dest = probe["destination"]
            probes[
                (
                    probe["source"]["namespace"],
                    dest["namespace"],
                    dest["pod"],
                    dest["uid"],
                    probe["observed"],
                    probe["reason"],
                    tuple(a["outcome"] for a in probe["attempts"]),
                )
            ] += 1
        key = r["relationId"]
        require(key not in relations, "Repeated relation")
        relations[key] = (
            r["source"],
            r["destination"],
            r["protocol"],
            r["port"],
            r["expected"],
            r["classification"],
            probes,
        )
    return {
        "policy": evidence["policySnapshotSha256"],
        "settings": evidence["effectiveConfig"],
        "tam": report["tamSha256"],
        "strategy": report["strategy"],
        "selection": plan["selectionRule"],
        "selected": sorted(r["relationId"] for r in plan["selectedRelations"]),
        "configuration": oam["config"],
        "summary": report["summary"],
        "code": report["exitCode"],
        "status": report["status"],
        "relations": relations,
    }


def check(cli, web):
    require(cli.resolve() != web.resolve(), "Choose two separate reports")
    a, b = result(cli), result(web)
    mismatches = [k for k in a if a[k] != b[k]]
    require(not mismatches, f"Different fields: {mismatches}")
    return {k: v for k, v in a.items() if k not in ("relations", "configuration")}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("cli", type=Path)
    parser.add_argument("web", type=Path)
    args = parser.parse_args()
    print(json.dumps(check(args.cli, args.web), indent=2))
