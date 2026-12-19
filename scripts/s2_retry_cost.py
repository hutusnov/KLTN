"""Retrospective cost model. A drift rejects the change, otherwise require full evidence."""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

from scripts.s2_decisions import audit, read, check
from scripts.s2_round_costs import summarize

DOCS = Path(__file__).resolve().parents[1] / "docs/experiments"
F, S = "full-matrix", "change-aware"


def estimate(rows, shared):
    saved = [r["full"] - r["selected"] for r in rows if r["reject"]]
    penalty = [r["selected"] for r in rows if not r["reject"]]
    check(saved and penalty and mean(saved) > 0, "Cannot infer crossover")
    full = sum(r["full"] for r in rows)
    retry = sum(r["full"] for r in rows if not r["reject"])
    combined = sum(r["selected"] for r in rows) + retry
    return dict(retries=len(penalty), selectedFirst=sum(
        not r["reject"] and r["first"] == S for r in rows),
        fullSeconds=round(full, 3), retrySeconds=round(retry, 3),
        combinedSeconds=round(combined, 3), sharedSeconds=round(shared, 3),
        branchSavingPct=round(100*(full-combined)/full, 2),
        withSharedSavingPct=round(100*(full-combined)/(full+shared), 2),
        breakEvenRejectPct=round(100*mean(penalty)/(mean(penalty)+mean(saved)), 2),
        meanRejectSaving=round(mean(saved), 3), meanRetryPenalty=round(mean(penalty), 3))


def replay(scale, roots, costs):
    check(audit(roots, 5 if scale == "small" else 1) ==
          read(DOCS / "s2-decisions.json")[scale], "Unexpected decision counts")
    groups = defaultdict(list)
    for root in roots:
        for row in read(root / "block.json")["rows"]:
            case = root / ("case%02d" % row["index"])
            if not (case / "verified.json").exists():
                continue
            v = read(case / "verified.json")
            times = v["strategyWallSeconds"]
            check(v["order"] == row["order"] and sorted(v["order"]) == [S, F], "Run order")
            codes = [read(case / S / app / "report.json")["exitCode"]
                     for app in ("teastore", "online-boutique")]
            check(sorted(codes) in ([1, 3], [3, 3]) and (1 in codes) == bool(v["selectedDrift"]),
                  "Unsupported decision")
            groups[row["round"]].append(dict(full=times[F], selected=times[S],
                                              reject=1 in codes, first=v["order"][0]))
    for number, rows in sorted(groups.items()):
        full, selected, shared = costs[scale, number]
        for name, expected in (("full", full), ("selected", selected)):
            check(abs(sum(r[name] for r in rows) - expected) < 0.003, "Timing mismatch")
        yield dict(scale=scale, round=number, **estimate(rows, shared))


if __name__ == "__main__":
    args = sys.argv[1:]
    i = args.index("--medium")
    with (DOCS / "s2-shared-costs.csv").open(encoding="utf8") as stream:
        costs = {(a, b): tuple(map(float, (f, s, h))) for a, b, _, f, s, h, *_ in
                 summarize(csv.DictReader(stream))}
    print(json.dumps([*replay("small", list(map(Path, args[:i])), costs),
                      *replay("medium", list(map(Path, args[i+1:])), costs)], indent=2))
