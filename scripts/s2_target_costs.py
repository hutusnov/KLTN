"""Disaggregate target probe costs without summing concurrent application times."""
import csv
import json
import math
from pathlib import Path
from statistics import median
import sys

from scripts.scale_stage_costs import measure
from scripts.score_single_node import check, read

ROOT = Path(__file__).resolve().parents[1] / "docs/experiments"
METHODS = {"full": "full-matrix", "s2": "change-aware"}
PREP = ("workloadReadiness", "preflight", "createProbePods", "probeReadinessAndPolicy")


def parts(data, totals, wall):
    stages = data["stageSeconds"]
    check(all(math.isfinite(x) and x >= 0 for x in stages.values()), "Invalid timing")
    check(0 < totals["window"] == stages["probeWindow"] <= wall, "Outside branch")
    controls = totals["pre"] + totals["post"]
    check(controls + totals["primary"] <= totals["window"] + .01, "Overlapping stages")
    return dict(branch=wall, preparation=sum(stages[k] for k in PREP),
                window=totals["window"], primary=totals["primary"], controls=controls,
                controlPct=100 * controls / totals["window"], cleanup=stages["cleanup"],
                stability=stages["stabilityChecks"], comparison=stages["oamAndDiff"])


def analyze(r1, r2, r3a, r3b, *later, include_order=False):
    check(len(later) in (0, 2), "Supply both rounds 4 and 5 or neither")
    rows, seen = [], set()
    for n in range(1, 4 + len(later)):
        path = ROOT / ("s2-small-r1/pairs.csv" if n == 1 else f"s2-small-r{23 if n <= 3 else 45}/pairs-r{n}.csv")
        with path.open(encoding="utf8") as stream:
            pairs = list(csv.DictReader(stream))
        check(sorted(int(r["index"]) for r in pairs) == list(range(18)), path)
        for pair in pairs:
            i = int(pair["index"])
            root = (r1, r2, r3a if i < 12 else r3b, *later)[n - 1]
            folder = root / f"case{i:02}"
            order, saved = read(folder / "order.json"), read(folder / "verified.json")
            check((order["round"], order["index"], order["key"], order["order"][0]) ==
                  (n, i, pair["case"], pair["first"]), folder)
            app = pair["case"].split("/")[0]
            row = dict(round=n, case=pair["case"])
            if include_order:
                row["first"] = pair["first"]
            for key, method in METHODS.items():
                ev = folder / method / app / "evidence.json"
                data = read(ev)
                check(data["status"] == "complete" and data["runId"] not in seen, ev)
                seen.add(data["runId"])
                totals = measure(ev)
                wall = float(pair[key + "Seconds"])
                check(wall == saved["strategyWallSeconds"][method] and
                      totals["window"] == float(pair[key + "TargetWindow"]) and
                      totals["samples"] == ({"teastore": 56, "online-boutique": 27}[app]
                                            if key == "full" else int(pair["s2Attempts"])), ev)
                row[key] = parts(data, totals, wall)
                if include_order:
                    stages = data["stageSeconds"]
                    row[key]["readiness"] = stages["workloadReadiness"] + stages["probeReadinessAndPolicy"]
            rows.append(row)
    return rows


def summarize(rows):
    results = []
    rounds = sorted({r["round"] for r in rows})
    check(rounds in ([1, 2, 3], [1, 2, 3, 4, 5]) and len(rows) == 18 * len(rounds), "Incomplete rounds")
    for n in rounds:
        for app in ("teastore", "online-boutique"):
            batch = [r for r in rows if r["round"] == n and r["case"].startswith(app + "/")]
            check(len({r["case"] for r in batch}) == len(batch) == 9, app)
            record = dict(round=n, application=app)
            for key in METHODS:
                record[key] = {k: round(median(r[key][k] for r in batch), 4) for k in batch[0][key]}
            record["medianReductionPct"] = {k: round(median(
                100 * (1 - r["s2"][k] / r["full"][k]) for r in batch), 2)
                for k in ("branch", "window", "primary", "controls")}
            results.append(record)
    return results


if __name__ == "__main__":
    rows = analyze(*map(Path, sys.argv[1:-1]))
    with Path(sys.argv[-1]).open("x", encoding="utf8") as stream:
        json.dump(summarize(rows), stream, indent=2)
        stream.write("\n")
