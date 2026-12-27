"""Describe medium S2 order strata without pooling different blocks."""
from collections import defaultdict
import csv
from math import isclose, isfinite
from pathlib import Path
from statistics import median
import sys

from scripts.prepare_s2 import FULL, S2, check

SOURCE = Path(__file__).resolve().parents[1] / "docs/experiments/s2-medium-final/pairs.csv"


def verify_clock(row, folder):
    from scripts.prepare_s2 import read
    order = read(folder / "order.json")
    check(order["key"] == row["case"] and order["round"] == int(row["round"])
          and order["index"] == int(row["index"]), "Wrong case")
    previous = None
    first = row["first"]
    check(order["order"] == [first, S2 if first == FULL else FULL], "Order mismatch")
    for strategy in order["order"]:
        clock = read(folder / strategy / "elapsed.json")
        start, end = clock["startMonotonic"], clock["endMonotonic"]
        expected = float(row["fullSeconds" if strategy == FULL else "s2Seconds"])
        check(isclose(end-start, expected, abs_tol=1e-6) and isclose(clock["wallSeconds"], expected),
              "Clock mismatch")
        check(previous is None or previous <= start, "Overlapping or reversed branches")
        previous = end


def summarize(rows, parent=None):
    groups = defaultdict(list)
    seen, cases = set(), defaultdict(set)
    for r in rows:
        n, i = int(r["round"]), int(r["index"])
        block = 1 + sum(i >= k for k in (6, 10, 14)) if n == 1 else 5 + (n-2)*2 + int(i >= 9)
        check(int(r["block"]) == block and (n, i) not in seen, "Unexpected block or duplicate")
        if parent is not None:
            from scripts.s2_endpoint_identity import DIRS
            name = DIRS[5+block] if n == 1 else f"med-r{n}-{9*(i//9):02}"
            verify_clock(r, parent / ("s2-" + name) / "out" / f"case{i:02}")
        seen.add((n, i))
        app = r["case"].split("/")[0]
        check(app in ("teastore", "online-boutique") and r["first"] in (FULL, S2), "Invalid stratum")
        cases[n].add(r["case"])
        full, s2 = float(r["fullSeconds"]), float(r["s2Seconds"])
        check(all(isfinite(v) and v > 0 for v in (full, s2)), "Invalid duration")
        reduction = 100 * (1 - s2/full)
        check(isclose(reduction, float(r["reductionPct"]), abs_tol=1e-7), "Inconsistent reduction")
        groups[n, block, app].append((r["first"], reduction))
    check(seen == {(n, i) for n in range(1, 6) for i in range(18)}, "Incomplete schedule")
    check(len(cases[1]) == 18 and all(v == cases[1] for v in cases.values()), "Different cases")
    for (n, block, app), values in sorted(groups.items()):
        row = dict(round=n, block=block, app=app)
        for strategy, prefix in ((FULL, "fullFirst"), (S2, "s2First")):
            data = [v for first, v in values if first == strategy]
            row[prefix+"Count"] = len(data)
            row[prefix+"MedianPct"] = round(median(data), 4) if data else None
            row[prefix+"MinimumPct"] = round(min(data), 4) if data else None
        yield row


if __name__ == "__main__":
    with SOURCE.open(encoding="utf8") as f:
        result = list(summarize(csv.DictReader(f), Path(sys.argv[2]) if len(sys.argv) > 2 else None))
    with Path(sys.argv[1]).open("x", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=result[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(result)
