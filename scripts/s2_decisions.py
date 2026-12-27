"""Audit report-level decisions separately from relation-level drift recall."""
import json
from collections import Counter
from pathlib import Path
import sys

from scripts.prepare_s2 import check, read


def decision(report):
    labels = {r["relationId"]: r["classification"] for r in report["relations"]}
    summary = report["summary"]
    check(len(labels) == len(report["relations"]) == summary["totalRelations"], "Relation count")
    counts = Counter(labels.values())
    check(all(summary[k] == counts[k] for k in ("match", "untested", "inconclusive",
                                               "over-permission", "under-permission")), "Counts")
    check(sum(counts[k] for k in ("match", "untested", "over-permission", "under-permission"))
          == len(labels), "Unexpected classification")
    check(not counts["inconclusive"], "Unresolved observation")
    observed = len(labels) - counts["untested"]
    drift = counts["over-permission"] + counts["under-permission"]
    status = "drift" if drift else "pass" if observed == len(labels) else "inconclusive"
    check(report["status"] == status and report["exitCode"] ==
          {"pass": 0, "drift": 1, "inconclusive": 3}[status], "Decision mismatch")
    check(report["runtimeExecuted"] == bool(observed), "Execution mismatch")
    return status if observed else "not-run", labels


def audit(roots, rounds):
    freq, cases, coverage = Counter(), {}, Counter()
    for root in roots:
        block = read(root / "block.json")
        for row in block["rows"]:
            path = root / ("case%02d" % row["index"])
            if not (path / "verified.json").exists():
                continue
            verified = read(path / "verified.json")
            check(verified["selectionRule"] == "relation-endpoints-v1", "Unexpected rule")
            target = row["key"].split("/")[0]
            check(target in ("teastore", "online-boutique"), "Unknown app")
            key = row["round"], row["index"]
            check(key not in cases, "Duplicate pair")
            cases[key] = row["key"]
            for app, size in (("teastore", 21), ("online-boutique", 27)):
                full, sub = [read(path / strategy / app / "report.json")
                             for strategy in ("full-matrix", "change-aware")]
                a, ref = decision(full)
                b, selected = decision(sub)
                check(full["tamSha256"] == sub["tamSha256"] and ref.keys() == selected.keys()
                      and len(ref) == size and "untested" not in ref.values(), "Reference scope")
                check(all(v == "untested" or v == ref[k] for k, v in selected.items()), "Disagreement")
                role = "target" if app == target else "other"
                freq[f"{role}/{a}/{b}"] += 1
                coverage[role + "Total"] += size
                coverage[role + "Observed"] += sum(v != "untested" for v in selected.values())
                for rid, v in ref.items():
                    if v != "match":
                        coverage["referenceDrift"] += 1
                        coverage["detected"] += selected[rid] == v
    check(set(cases) == {(r, i) for r in range(1, rounds+1) for i in range(18)}, "Pair inventory")
    check(len(set(cases.values())) == 18 and all(
        len({cases[r, i] for i in range(18)}) == 18 for r in range(1, rounds+1)),
          "Mutation inventory")
    return dict(pairs=len(cases), decisions=dict(sorted(freq.items())), relations=coverage)


if __name__ == "__main__":
    args = sys.argv[1:]
    split = args.index("--medium")
    print(json.dumps(dict(small=audit(list(map(Path, args[:split])), 5),
                          medium=audit(list(map(Path, args[split+1:])), 1)), indent=2))
