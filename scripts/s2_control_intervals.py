"""Measure sequential command intervals in existing S2 controls, excluding reversed order."""
import csv
import math
from pathlib import Path
import sys

from scripts.s2_endpoint_identity import FULL, S2, audit, check


def timing(first, second):
    for step in (first, second):
        a, b, wall = (step[k] for k in ("startMonotonic", "endMonotonic", "wallSeconds"))
        check(all(map(math.isfinite, (a, b, wall))) and 0 <= a < b and
              math.isclose(b-a, wall, abs_tol=1e-6), "Invalid interval")
    gap = second["startMonotonic"] - first["endMonotonic"]
    check(gap >= 0, "Overlapping branches")
    return gap, second["endMonotonic"] - first["startMonotonic"]


def observe(path, load, order, medium, block):
    target = order["key"].split("/")[0]
    control = order["key"].endswith("/equivalent-peer")
    for app in ("teastore", "online-boutique"):
        for stage in (FULL, S2):
            code = load(path / stage / (app + ".time.json"))["exit"]
            expected = 1 if target == app and not control else (3 if stage == S2 else 0)
            check(code == expected, (path, stage, app, code))
    first, second = order["order"]
    steps = {k: load(path / k / "elapsed.json") for k in (FULL, S2)}
    gap, elapsed = timing(steps[first], steps[second])
    if control:
        return dict(profile="medium" if medium else "small", block=block, round=order["round"],
                    index=order["index"], case=order["key"], first=first,
                    s2Seconds=steps[S2]["wallSeconds"], fullSeconds=steps[FULL]["wallSeconds"],
                    gapSeconds=gap, s2ThenFullSeconds=elapsed if first == S2 else None)


def replay(parent):
    rows = []
    def collect(*args):
        row = observe(*args)
        if row:
            rows.append(row)
    pairs = list(audit(parent, complete=True, observe_pair=collect))
    check(len(pairs) == 180 and len(rows) == 20 and len({
        (r["profile"], r["round"], r["case"]) for r in rows}) == 20, "Control coverage")
    return rows


if __name__ == "__main__":
    data = replay(Path(sys.argv[1]))
    with Path(sys.argv[2]).open("x", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(data)
