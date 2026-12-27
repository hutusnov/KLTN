"""Compare S2 round one within matched slots, keeping individual block timings."""
import argparse
import csv
from pathlib import Path

from scripts.prepare_s2 import FULL, S2, check, prepare
from scripts.replay_medium_fragments import match_cases
from scripts.summarize_s2 import collect


def slots(pairs):
    check(len(pairs) == 18 and all(p["round"] == 1 for p in pairs)
          and {p["index"] for p in pairs} == set(range(18))
          and len({p["key"] for p in pairs}) == 18, "Expected exactly 18 distinct round-one cases")
    return {p["index"]: p for p in pairs}


def compare(small, medium):
    first = slots(collect(prepare("small"), [small])["pairs"])
    plan = prepare("medium")
    blocks = [collect(plan, [root], recovered=[root] if i == 0 else [])
              for i, root in enumerate(medium)]
    second = slots([r for block in blocks for r in block["pairs"]])
    for i in range(18):
        a, b = first[i], second[i]
        path = f"case{i:02d}"
        root = Path(b["block"])
        match_cases(small / path, root / path)
        check(a["key"] == b["key"] and a["order"] == b["order"], "Different trial")
        row = dict(index=i, case=a["key"], first=a["order"][0], mediumBlock=medium.index(root) + 1,
                   sameReference=a["referenceDrift"] == b["referenceDrift"],
                   sameSelection=a["selectedDrift"] == b["selectedDrift"])
        for scale, pair in (("small", a), ("medium", b)):
            row[scale + "FullSeconds"] = pair["strategyWallSeconds"][FULL]
            row[scale + "S2Seconds"] = pair["strategyWallSeconds"][S2]
            row[scale + "ReductionPct"] = pair["timeReductionPct"]
        row["differencePoints"] = b["timeReductionPct"] - a["timeReductionPct"]
        yield row


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("small", type=Path)
    parser.add_argument("medium", type=Path, nargs=4)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    results = list(compare(args.small, args.medium))
    with args.output.open("x", encoding="utf8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=list(results[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)
