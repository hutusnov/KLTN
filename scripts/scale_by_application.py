"""Group trials by the application changed, not all applications present."""
import csv
import json
from pathlib import Path
import sys

from scripts.prepare_s2 import save
from scripts.score_single_node import check

ROOT = Path(__file__).resolve().parents[1] / "docs/experiments"


def read(name):
    with (ROOT / name).open(encoding="utf-8-sig") as source:
        return list(csv.DictReader(source))


def group(s1, s2):
    keys = {(r["case"], int(r["round"])) for r in s1}
    check(len(s1) == len(s2) == len(keys) == 45, "Expected 45 distinct pairs")
    check(keys == {(case, n) for case, _ in keys for n in range(1, 6)}, "Missing round")
    check(keys == {(r["case"].split("/")[1], int(r["round"])) for r in s2}, "Different schedule")
    totals = {"s1Pairs": len(s1), "s2Pairs": len(s2), "cases": len(keys)//5}
    for key in ("fullAttempts", "s2Attempts", "hits", "reference"):
        totals[key] = sum(int(r[key]) for r in s2)
    totals["s2ReductionPct"] = 100 * (1 - totals["s2Attempts"] / totals["fullAttempts"])
    totals["s1FullAttempts"] = sum(int(r["full_attempts"]) for r in s1)
    totals["s1Attempts"] = sum(int(r["change_attempts"]) for r in s1)
    return totals


def report():
    first = read("ec2-180/pairs.csv")
    second = {"small": [], "medium": read("s2-medium-final/pairs.csv")}
    for n in range(1, 6):
        path = "s2-small-r1/pairs.csv" if n == 1 else f"s2-small-r{23 if n < 4 else 45}/pairs-r{n}.csv"
        for row in read(path):
            full, selected = (json.loads(row[k]) for k in ("referenceDrift", "selectedDrift"))
            hits = sum(selected.get(k) == v for k, v in full.items())
            second["small"].append(dict(row, round=n, reference=len(full), hits=hits))
    check(len(first) == sum(map(len, second.values())) == 180, "Pair totals")
    return {scale: {app: group([r for r in first if r["application"] == app and r["profile"] == scale],
                               [r for r in rows if r["case"].startswith(app + "/")])
                    for app in ("teastore", "online-boutique")} for scale, rows in second.items()}


if __name__ == "__main__":
    save(Path(sys.argv[1]), report())
