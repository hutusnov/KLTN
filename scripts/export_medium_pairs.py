"""Export paired rows from the audited S2 medium blocks, keeping timing separate."""
import csv
from pathlib import Path
from statistics import median
import sys

from scripts.audit_s2_completion import audit, check, read, save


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
            hits = sum(selected.get(k) == label for k, label in full.items())
            a, b = (v["strategyWallSeconds"][s] for s in ("full-matrix", "change-aware"))
            reduction = 100 * (1 - b / a)
            check(abs(reduction - v["timeReductionPct"]) < 1e-6, "Wall time")
            times.append(reduction)
            rows.append(dict(block=num, round=rnd, index=i, case=r["key"], first=r["order"][0],
                             fullAttempts=v["attempts"]["full-matrix"], s2Attempts=v["attempts"]["change-aware"],
                             fullSeconds=a, s2Seconds=b, reductionPct=reduction, reference=len(full),
                             hits=hits, selected=len(selected), untested=len(v["untested"]),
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
