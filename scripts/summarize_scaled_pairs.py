"""Aggregate validated, paired single-node evidence. Retain missing cells explicitly."""

import argparse
import csv
import json
from pathlib import Path
from statistics import median, quantiles

from scripts.audit_scale_method import strata, verify_block, verify_pair
from scripts.score_single_node import check, read, score


def ratio(n, d):
    return n / d if d else None


def metrics(rows, strategy):
    totals = {
        k: sum(r[strategy][k] for r in rows)
        for k in (
            "tp",
            "fp",
            "fn",
            "tn",
            "untested",
            "wrongDirection",
            "over",
            "under",
            "attempts",
            "controls",
        )
    }
    t, f, n, b = (totals[k] for k in ("tp", "fp", "fn", "tn"))
    return {
        **totals,
        "precision": ratio(t, t + f),
        "recall": ratio(t, t + n),
        "f1": ratio(2 * t, 2 * t + f + n),
        "falsePositiveRate": ratio(f, f + b),
    }


def describe(group):
    if not group:
        return {"pairs": 0}
    full, change = [metrics(group, s) for s in ("full", "change")]
    delta = (
        None
        if full["recall"] is None or change["recall"] is None
        else full["recall"] - change["recall"]
    )
    reductions = [row["reductionPct"] for row in group]
    return {
        "pairs": len(group),
        "full": full,
        "change": change,
        "recallLoss": delta,
        "medianTimeReductionPct": median(reductions),
        "quartilesPct": quantiles(reductions, n=4, method="inclusive")
        if len(group) > 1
        else None,
        "medianAttemptReductionPct": median(row["probeReductionPct"] for row in group),
        "slowerPairs": sum(r < 0 for r in reductions),
    }


def aggregate(entries):
    seen = set()
    for row in entries:
        key = tuple(row[k] for k in ("profile", "round", "application", "case"))
        check(key not in seen, f"Duplicate pair {key}")
        seen.add(key)
    profiles = {}
    for p in sorted({r["profile"] for r in entries}):
        data = [r for r in entries if r["profile"] == p]
        keys = sorted({(r["application"], r["case"]) for r in data})
        by_case = {}
        for a, k in keys:
            group = [r for r in data if (r["application"], r["case"]) == (a, k)]
            by_case[a + "/" + k] = {
                **describe(group),
                "rounds": sorted(r["round"] for r in group),
            }
        complete = [g for g in by_case.values() if g["rounds"] == [1, 2, 3, 4, 5]]
        profiles[p] = {
            "all": describe(data),
            "applications": {
                a: describe([r for r in data if r["application"] == a])
                for a in ["teastore", "online-boutique"]
            },
            "cases": by_case,
            "completeFiveRoundCases": len(complete),
            "medianOfCaseMediansPct": median(
                g["medianTimeReductionPct"] for g in complete
            )
            if len(complete) == 18
            else None,
        }
    return profiles


def summarize(directories, output):
    entries = []
    inputs = set()
    blocks = []
    for d in directories:
        profile = read(d / "out/profile.json")
        meta = read(d / "run.json")
        inputs.add(meta["inputSha256"])
        limit = verify_block(d)
        rows = score(d, partial=True)
        blocks.append(
            {
                "directory": d.name,
                "verifiedPairs": len(rows),
                "requested": profile["count"],
                "profile": profile["profile"],
                "offset": profile["offset"],
                "round": profile["round"],
            }
        )
        for i, row in enumerate(rows, profile["offset"]):
            verify_pair(d, i, row["application"])
            entries.append(
                {
                    **row,
                    "profile": profile["profile"],
                    "block": d.name,
                    "index": i,
                    "ssmLimitSeconds": limit,
                }
            )
    check(len(inputs) == 1, "Input archives differ")
    summary = {
        "independentReview": "pending",
        "inputSha256": next(iter(inputs)),
        "blocks": blocks,
        "timingStrata": strata(entries),
        "profiles": aggregate(entries),
    }
    output.mkdir(parents=True, exist_ok=False)
    for name, obj in [("summary", summary), ("pairs", entries)]:
        (output / (name + ".json")).write_text(
            json.dumps(obj, indent=2, allow_nan=False), encoding="utf8"
        )
    with (output / "pairs.csv").open("x", newline="", encoding="utf8") as f:
        for i, row in enumerate(entries):
            fields = {
                k: v for k, v in row.items() if k not in ("full", "change", "order")
            }
            fields["first"] = row["order"][0]
            for method in ("full", "change"):
                fields.update({method + "_" + k: v for k, v in row[method].items()})
            if i == 0:
                writer = csv.DictWriter(f, fieldnames=list(fields))
                writer.writeheader()
            writer.writerow(fields)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("directories", nargs="+", type=Path)
    args = parser.parse_args()
    print(json.dumps(summarize(args.directories, args.output)["blocks"]))
