"""Estimate remaining medium blocks from round-one monotonic intervals, offline."""
import argparse
from math import ceil, isfinite
from statistics import median
from pathlib import Path

from scripts.prepare_s2 import check, prepare, read, save, FULL, S2


def timings(roots, schedule):
    blocks, durations = [], {}
    for root, start, end in zip(roots, (0, 6, 10, 14), (6, 10, 14, 18), strict=True):
        def interval(path):
            elapsed = read(root / path / "elapsed.json")
            a, b = elapsed["startMonotonic"], elapsed["endMonotonic"]
            check(isfinite(a) and isfinite(b) and 0 < b - a and
                  abs(b - a - elapsed["wallSeconds"]) < 0.1, path)
            return a, b

        first, last = interval("baseline0")
        for j in (1, 2):
            a, b = interval(f"baseline{j}")
            check(last <= a, "Overlapping baselines")
            last = b
        blocks.append(last - first)
        for i in range(start, end):
            folder = Path(f"case{i:02d}")
            row = read(root / folder / "order.json")
            check(row == schedule[i] and row["round"] == 1, "Reference slot changed")
            previous = last
            for stage in [*row["order"], "restored"]:
                a, b = interval(folder / stage)
                check(last <= a, "Overlapping stages")
                last = b
            durations[row["key"]] = last - previous
    check(len(durations) == 18, "Incomplete reference")
    return blocks, durations


def partition(schedule, size, blocks, durations, limit):
    check(1 <= size <= 18, "Invalid block size")
    result = []
    for n in range(2, 6):
        rows = [r for r in schedule if r["round"] == n]
        check([r["index"] for r in rows] == list(range(18))
              and {r["key"] for r in rows} == set(durations), "Invalid remaining round")
        for offset in range(0, 18, size):
            batch = rows[offset:offset + size]
            estimate = median(blocks) + sum(durations[r["key"]] for r in batch)
            budget = ceil(1.1 * max(blocks)) + len(batch) * ceil(1.1 * max(durations.values())) + 1500
            check(budget <= limit, "Exceeds planning limit")
            result.append(dict(round=n, offset=offset, count=len(batch),
                               fullFirst=sum(r["order"][0] == FULL for r in batch),
                               s2First=sum(r["order"][0] == S2 for r in batch),
                               measurementSeconds=round(estimate, 2), budgetSeconds=budget))
    return result


def estimate(roots):
    schedule = prepare("medium")["schedule"]
    blocks, durations = timings(roots, schedule)
    return dict(baselineSeconds=blocks, pairSeconds=durations, reserveSeconds=1500,
                fourHours=partition(schedule, 4, blocks, durations, 14400),
                eightHours=partition(schedule, 9, blocks, durations, 28800))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("roots", nargs=4, type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    save(args.output, estimate(args.roots))
