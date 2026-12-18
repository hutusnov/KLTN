"""Audit baseline and restoration checks separately from paired S2 branch costs."""
import csv
from math import isfinite
from pathlib import Path
import sys

from scripts.prepare_s2 import FULL, S2, check, read, ROOT

DOCS = ROOT.parent / "docs/experiments"
BLOCKS = [(1, 0, 18), (2, 0, 18), (3, 0, 12), (3, 12, 18), (4, 0, 18), (5, 0, 18),
          (1, 0, 6), (1, 6, 10), (1, 10, 14), (1, 14, 18)]


def reference(n, medium):
    if medium:
        path = DOCS / "s2-matched-r1.csv"
    elif n == 1:
        path = DOCS / "s2-small-r1/pairs.csv"
    else:
        path = DOCS / f"s2-small-r{23 if n <= 3 else 45}/pairs-r{n}.csv"
    with path.open(encoding="utf8") as stream:
        rows = list(csv.DictReader(stream))
    check([int(r["index"]) for r in rows] == list(range(18)), path)
    return rows


def interval(path, previous):
    data = read(path / "elapsed.json")
    a, b, duration = (data[k] for k in ("startMonotonic", "endMonotonic", "wallSeconds"))
    check(all(map(isfinite, (a, b, duration))) and previous <= a < b and duration > 0
          and abs(b - a - duration) < .001, path)
    return b, duration


def validate_shared(path, medium, wall, seen):
    for app, size, count in (("teastore", 21, 356 if medium else 56),
                             ("online-boutique", 27, 117 if medium else 27)):
        timing = read(path / (app + ".time.json"))
        r = read(path / app / "report.json")
        s = r["summary"]
        check(timing["exit"] == r["exitCode"] == 0 and 0 < timing["elapsed"] <= wall
              and r["runId"] not in seen and r["runtimeExecuted"] is True and r["strategy"] == FULL
              and s["match"] == s["totalRelations"] == s["fullyObservedRelations"] == size
              and s["plannedProbes"] == s["attemptCount"] == count, path)
        seen.add(r["runId"])


def audit(roots):
    seen = set()
    for block, (root, (n, start, stop)) in enumerate(zip(roots, BLOCKS, strict=True), 1):
        medium = block > 6
        refs = reference(n, medium)
        prev = 0
        times = dict(baseline=0, full=0, selected=0, restored=0)
        for j in range(3):
            path = root / f"baseline{j}"
            prev, wall = interval(path, prev)
            validate_shared(path, medium, wall, seen)
            times["baseline"] += wall
        for i in range(start, stop):
            case = root / f"case{i:02}"
            order = read(case / "order.json")
            ref = refs[i]
            check((order["round"], order["index"], order["key"], order["order"][0])
                  == (n, i, ref["case"], ref["first"]) and sorted(order["order"]) == sorted([FULL, S2]), case)
            for strategy in order["order"]:
                prev, wall = interval(case / strategy, prev)
                full = strategy == FULL
                column = (("mediumFull" if full else "mediumS2") if medium else ("full" if full else "s2"))
                check(wall == float(ref[column + "Seconds"]), case)
                times["full" if full else "selected"] += wall
            prev, wall = interval(case / "restored", prev)
            validate_shared(case / "restored", medium, wall, seen)
            times["restored"] += wall
        yield dict(profile="medium" if medium else "small", round=n, first=start, last=stop-1,
                   pairs=stop-start, **{k+"Seconds": round(v, 3) for k, v in times.items()})


if __name__ == "__main__":
    rows = list(audit(list(map(Path, sys.argv[1:-1]))))
    with Path(sys.argv[-1]).open("x", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
