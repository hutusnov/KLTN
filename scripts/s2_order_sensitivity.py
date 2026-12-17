"""Reproduce the S2 small-scale run-order sensitivity table."""
import csv
import math
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1] / "docs" / "experiments"
FULL, S2 = "full-matrix", "change-aware"


def read_round(number):
    folder = ("1", "23", "23", "45", "45")[number - 1]
    name = "pairs.csv" if number == 1 else f"pairs-r{number}.csv"
    path = ROOT / f"s2-small-r{folder}" / name
    data = {}
    with path.open(encoding="utf-8-sig", newline="") as src:
        for row in csv.DictReader(src):
            case, first = row["case"], row["first"]
            full, s2 = float(row["fullSeconds"]), float(row["s2Seconds"])
            if case in data or first not in (FULL, S2) or min(full, s2) <= 0:
                raise ValueError((path, case))
            value = 100 * (1 - s2 / full)
            if not math.isclose(value, float(row["reductionPct"]), abs_tol=1e-7):
                raise ValueError((path, case, value))
            data[case] = first, value
    if len(data) != 18 or sum(first == FULL for first, _ in data.values()) != 9:
        raise ValueError(path)
    return data


def contrasts(rounds):
    cases = set(rounds[0])
    if any(set(r) != cases for r in rounds):
        raise ValueError("Different case sets")
    for case in sorted(cases):
        groups = [[r[case][1] for r in rounds if r[case][0] == f] for f in (FULL, S2)]
        if min(map(len, groups)) != 2:
            raise ValueError(case)
        yield case, median(groups[0]) - median(groups[1])


if __name__ == "__main__":
    data = [read_round(i) for i in range(1, 6)]
    for label, rounds in [("1–5", data), ("1, 2, 4, 5", data[:2] + data[3:])]:
        pairs = list(contrasts(rounds))
        for app in ("teastore", "online-boutique"):
            values = [v for case, v in pairs if case.startswith(app + "/")]
            if len(values) != 9:
                raise ValueError(app)
            print(f"| {label} | {app} | {median(values):+.3f} | {min(values):+.3f} | {max(values):+.3f} |")
