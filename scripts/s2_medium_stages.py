"""Export medium round 1 timings per case, retaining original batch boundaries."""
import argparse
import csv
from pathlib import Path

from scripts.prepare_s2 import check, prepare
from scripts.s2_matched_round import slots
from scripts.s2_target_costs import METHODS, measure, parts, read
from scripts.summarize_s2 import collect


def export(roots):
    plan = prepare("medium")
    pairs = slots([p for n, root in enumerate(roots)
                   for p in collect(plan, [root], recovered=[] if n else [root])["pairs"]])
    seen = set()
    for i in range(18):
        pair = pairs[i]
        block = sum(i >= start for start in (6, 10, 14))
        root = roots[block]
        check(Path(pair["block"]) == root, "Unexpected block order")
        app = pair["app"]
        row = dict(block=block + 1, index=i, case=pair["key"], first=pair["order"][0],
                   referenceDrifts=len(pair["referenceDrift"]),
                   sameDrifts=pair["referenceDrift"] == pair["selectedDrift"])
        for prefix, method in METHODS.items():
            path = root / f"case{i:02}" / method / app / "evidence.json"
            data = read(path)
            check(data["status"] == "complete" and data["runId"] not in seen, path)
            seen.add(data["runId"])
            totals = measure(path)
            check(totals["window"] == pair["probeWindowSeconds"][method][app], path)
            if prefix == "s2":
                check(totals["samples"] == pair["attempts"][method], path)
            stages = parts(data, totals, pair["strategyWallSeconds"][method])
            row[prefix + "_targetSamples"] = totals["samples"]
            for key in ("branch", "preparation", "window", "primary", "controls", "cleanup"):
                row[prefix + "_" + key + "Seconds"] = stages[key]
        yield row


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("blocks", nargs=4, type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rows = list(export(args.blocks))
    with args.output.open("x", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
