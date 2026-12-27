"""Per-pair screening and modeled confirmation, excluding shared lab steps."""
import csv
import json
import math
from pathlib import Path
from statistics import median
import sys

from scripts.s2_retry_cost import (DOCS, audit_times, by_target, check, estimate,
                                   paired_rows, read, verified_costs)


def report(rows):
    check(rows and all(math.isfinite(r[k]) and r[k] > 0 for r in rows
                       for k in ("full", "selected")), "Invalid duration")
    full = [r["full"] for r in rows]
    selected = [r["selected"] for r in rows]
    combined = [r["selected"] + (0 if r["reject"] else r["full"]) for r in rows]

    def compare(values):
        savings = [100 * (f - v) / f for f, v in zip(full, values)]
        return dict(medianPairSavingPct=round(median(savings), 2),
                    totalSavingPct=round(100 * (1 - sum(values) / sum(full)), 2),
                    slowerPairs=sum(x < 0 for x in savings),
                    totalSeconds=round(sum(values), 3))

    return dict(pairs=len(rows), fullSeconds=round(sum(full), 3),
                measuredScreen=compare(selected), modeledConfirmation=compare(combined))


def summarize(scale, roots, costs):
    published = [x for x in read(DOCS / "s2-retry-cost.json") if x["scale"] == scale]
    rows = []
    for n, batch, shared in paired_rows(scale, roots, costs):
        by_target(batch)
        check(dict(scale=scale, round=n, **estimate(batch, shared)) in published, "Round differs")
        rows.extend(batch)
    check(len(rows) == 18 * len(published), "Missing round")
    return dict(allPairs=report(rows), drift=report([r for r in rows if r["reject"]]),
                controls=report([r for r in rows if not r["reject"]]))


if __name__ == "__main__":
    args = sys.argv[1:]
    split = args.index("--medium")
    sets = dict(small=list(map(Path, args[:split])), medium=list(map(Path, args[split+1:])))
    with (DOCS / "s2-shared-costs.csv").open(encoding="utf8") as f:
        costs = verified_costs(audit_times(sets["small"] + sets["medium"]), csv.DictReader(f))
    print(json.dumps({k: summarize(k, v, costs) for k, v in sets.items()}, indent=2))
