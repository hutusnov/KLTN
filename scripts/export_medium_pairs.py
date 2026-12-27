"""Export paired rows from the audited S2 medium blocks, keeping timing separate."""
import csv
from pathlib import Path
from statistics import median
import sys

from scripts.audit_s2_completion import audit, check, read, save


def tested_relations(folder):
    tested = set()
    attempts = 0
    for app in ("online-boutique", "teastore"):
        oam = read(folder / app / "oam.json")
        plan = {p["id"]: p["relationId"] for p in oam["plan"]}
        check(len(plan) == len(oam["plan"]), "Duplicate probe")
        check({a["probeId"] for a in oam["attempts"]} == set(plan), "Plan/attempt mismatch")
        attempts += len(oam["attempts"])
        tested.update(f"{app}/{rid}" for rid in plan.values())
    return tested, attempts


def export(dest, roots):
    report = audit(roots, recovered=roots[0])
    check(not report["missing"] and report["verifiedPairs"] == 90, "Incomplete schedule")
    rows, blocks = [], []
    for num, (root, meta) in enumerate(zip(roots, report["blocks"], strict=True), 1):
        schedule = {r["index"]: r for r in read(root / "block.json")["rows"]}
        times = []
        for rnd, i in meta["slots"]:
            r = schedule[i]
            v = read(root / f"case{i:02d}" / "verified.json")
            check(r["round"] == rnd and r["order"] == v["order"], "Order")
            full, selected = v["referenceDrift"], v["selectedDrift"]
            folder = root / f"case{i:02d}"
            tested, attempts = tested_relations(folder / "change-aware")
            universe, full_attempts = tested_relations(folder / "full-matrix")
            check(attempts == v["attempts"]["change-aware"] and
                  full_attempts == v["attempts"]["full-matrix"], "Attempt count")
            check(len(universe) == 48 and tested <= universe and
                  universe - tested == set(v["untested"]), "Coverage mismatch")
            check(set(selected) <= tested, "Untested alert")
            hits = sum(selected.get(k) == label for k, label in full.items())
            a, b = (v["strategyWallSeconds"][s] for s in ("full-matrix", "change-aware"))
            reduction = 100 * (1 - b / a)
            check(abs(reduction - v["timeReductionPct"]) < 1e-6, "Wall time")
            times.append(reduction)
            rows.append(dict(block=num, round=rnd, index=i, case=r["key"], first=r["order"][0],
                             fullAttempts=v["attempts"]["full-matrix"], s2Attempts=v["attempts"]["change-aware"],
                             fullSeconds=a, s2Seconds=b, reductionPct=reduction, reference=len(full),
                             hits=hits, selectedDrift=len(selected),
                             testedRelations=" ".join(sorted(tested)), untested=len(v["untested"]),
                             disagreements=len(v["disagreementOnTested"])))
        blocks.append(dict(block=num, pairs=len(times), medianReductionPct=median(times)))
    dest.mkdir()
    save(dest / "audit.json", report)
    save(dest / "blocks.json", blocks)
    with (dest / "pairs.csv").open("x", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    export(Path(sys.argv[1]), list(map(Path, sys.argv[2:])))
