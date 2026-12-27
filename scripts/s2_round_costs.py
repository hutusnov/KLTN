"""Summarize completed rounds from the audited S2 timing CSV."""
import csv
from collections import defaultdict
from decimal import Decimal
from pathlib import Path


def summarize(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["profile"], int(row["round"])].append(row)
    for (scale, number), batches in groups.items():
        next_case = 0
        full = selected = shared = Decimal(0)
        for row in sorted(batches, key=lambda r: int(r["first"])):
            end = int(row["last"]) + 1
            if int(row["first"]) != next_case or end <= next_case or end-next_case != int(row["pairs"]):
                raise ValueError("Invalid case range")
            next_case = end
            values = [Decimal(row[k + "Seconds"]) for k in ("full", "selected", "baseline", "restored")]
            if any(not v.is_finite() or v <= 0 for v in values):
                raise ValueError("Invalid duration")
            full += values[0]
            selected += values[1]
            shared += values[2] + values[3]
        if next_case != 18:
            raise ValueError("Incomplete round")
        delta = 100 * (full - selected)
        yield (scale, number, len(batches), full, selected, shared,
               f"{delta/full:.2f}", f"{delta/(full+shared):.2f}")


if __name__ == "__main__":
    source = Path(__file__).resolve().parents[1] / "docs/experiments/s2-shared-costs.csv"
    with source.open(encoding="utf8", newline="") as stream:
        for result in summarize(csv.DictReader(stream)):
            print("| " + " | ".join(map(str, result)).replace(".", ",") + " |")
