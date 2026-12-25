"""Compare identical case, repetition and order across three scale configurations."""
import csv
from pathlib import Path
from statistics import median
import sys

from scripts.large_reduced import FULL, S2, progress, block_plan, collect, save, check
from scripts.recalculate_thesis import SMALL, pct

DOCS = Path(__file__).resolve().parents[1] / "docs/experiments"


def reference():
    def rows(name):
        with (DOCS / name).open(encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))
    small = [dict(r, round=i) for i, name in enumerate(SMALL, 1) for r in rows(name)]
    medium = rows("s2-medium-final/pairs.csv")
    result = {}
    for profile, data in (("small", small), ("medium", medium)):
        table = {(int(r["round"]), int(r["index"])): r for r in data}
        check(len(data) == len(table) == 90, "Duplicate or missing pair")
        result[profile] = table
    return result


def stats(full, selected, a, b):
    check(a > 0 and b >= 0, "Attempt count")
    return dict(fullSeconds=full, selectedSeconds=selected, fullAttempts=a, selectedAttempts=b,
                timePct=pct(full, selected))


def compare(pairs, tables):
    rows = []
    for pair in pairs:
        slot = pair["round"], pair["index"]
        row = {k: pair[k] for k in ("round", "index", "key", "order")}
        for profile in ("small", "medium"):
            source = tables[profile][slot]
            check((source["case"], source["first"]) == (pair["key"], pair["order"][0]), "Order or case")
            row[profile] = stats(float(source["fullSeconds"]), float(source["s2Seconds"]),
                                 int(source["fullAttempts"]), int(source["s2Attempts"]))
            check(abs(row[profile]["timePct"] - float(source["reductionPct"])) < .01, "Time mismatch")
        t, n = pair["strategyWallSeconds"], pair["attempts"]
        row["large"] = stats(t[FULL], t[S2], n[FULL], n[S2])
        rows.append(row)
    summary = {}
    for k in ("small", "medium", "large"):
        values = [row[k]["timePct"] for row in rows]
        summary[k] = dict(minimum=min(values), median=median(values), maximum=max(values),
                          fullAttempts=sum(row[k]["fullAttempts"] for row in rows),
                          selectedAttempts=sum(row[k]["selectedAttempts"] for row in rows))
    return dict(rows=rows, timeReductionPctAndAttempts=summary)


if __name__ == "__main__":
    output, first, *other = map(Path, sys.argv[1:])
    plan = block_plan("large")
    data = collect(plan, [first, *other], bounded=[first])
    result = progress(plan, data)
    result["matched"] = compare(data["pairs"], reference())
    save(output, result)
