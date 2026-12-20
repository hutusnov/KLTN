"""Scenario analysis only. Positive seconds favor screening then confirmation."""
import csv
import json
import math
import sys
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "docs/experiments/s2-retry-targets.json"


def benefit(percent, saved, penalty, overhead=0):
    if not (0 <= percent <= 100 and saved > 0 and penalty >= 0 and overhead >= 0
            and all(map(math.isfinite, (percent, saved, penalty, overhead)))):
        raise ValueError("Invalid probability or duration")
    return (percent * saved - (100 - percent) * (penalty + overhead)) / 100


def scenarios(blocks):
    expected = [("small", n) for n in range(1, 6)] + [("medium", 1)]
    if [(b["scale"], b["round"]) for b in blocks] != expected:
        raise ValueError("Expected five small rounds and one medium round")
    for b in blocks:
        if b["retries"] != 2 or set(b["targets"]) != {"teastore", "online-boutique"}:
            raise ValueError("Invalid application mix")
        for app, row in b["targets"].items():
            saved, penalty = row["meanRejectSaving"], row["meanRetryPenalty"]
            if abs(benefit(row["breakEvenRejectPct"], saved, penalty)) > .001 + .00005*(saved+penalty):
                raise ValueError("Inconsistent crossover")
            for percent in (5, 10, 20):
                yield dict(scale=b["scale"], round=b["round"], target=app, rejectPct=percent,
                           secondsSaved=round(benefit(percent, saved, penalty), 3),
                           secondsSavedWith5sHandoff=round(benefit(percent, saved, penalty, 5), 3))


if __name__ == "__main__":
    rows = list(scenarios(json.loads(SOURCE.read_bytes())))
    with Path(sys.argv[1]).open("x", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
