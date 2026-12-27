"""Audit only the frozen 12-pair subset. Always retain the original 90-slot denominator."""
import argparse
from collections import defaultdict
from pathlib import Path

from scripts.run_s2_block import block_plan, check, save, FULL, S2
from scripts.summarize_s2 import collect, describe

BLOCKS = ((1, 0), (2, 15), (2, 7), (2, 9), (3, 4), (5, 10))
KEYS = {"teastore/missing-rule", "online-boutique/target-mismatch"} | {
    app + "/" + case for app in ("teastore", "online-boutique")
    for case in ("equivalent-peer", "missing-app-policy")}
REVISION = "11b57f06c84e07374e7cbbfd5631f42f70f0f9f6"


def subset(plan):
    check(plan["profile"] == "large" and len(plan["schedule"]) == 90, "Wrong schedule")
    slots = {(r["round"], r["index"]): r for r in plan["schedule"]}
    check(len(slots) == 90, "Repeated slot")
    rows = [slots[r, i] for r, start in BLOCKS for i in (start, start + 1)]
    check({(row["key"], tuple(row["order"])) for row in rows} ==
          {(k, order) for k in KEYS for order in ((FULL, S2), (S2, FULL))}, "Unbalanced design")
    return rows


def progress(plan, data):
    rows = subset(plan)
    check(data["profile"] == "large" and data["environment"]["git"] == REVISION, "Wrong source")
    seen, grouped = set(), defaultdict(list)
    for pair in data["pairs"]:
        slot = pair["round"], pair["index"]
        check(slot not in seen and any(all(pair[k] == r[k] for k in ("round", "index", "order", "key"))
                                       for r in rows), "Repeated or unplanned pair")
        seen.add(slot)
        grouped[pair["key"]].append(pair)
    missing = [r for r in rows if (r["round"], r["index"]) not in seen]
    check(data["scheduleComplete"] is False, "Cannot claim original series")
    return dict(planned=12, measured=len(seen), reducedComplete=not missing, originalPlanned=90,
                originalComplete=False, missing=missing, series=rows,
                byCase={k: describe(g) for k, g in sorted(grouped.items())},
                overall=describe(data["pairs"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("folders", type=Path, nargs="+")
    parser.add_argument("--bounded", type=Path, action="append", default=[])
    args = parser.parse_args()
    plan = block_plan("large")
    result = progress(plan, collect(plan, args.folders, bounded=args.bounded))
    save(args.output, result)
    print(result["measured"], "/", result["planned"])
