"""Offline wall-time breakdown for validated full-matrix pairs."""

import argparse
import json
from pathlib import Path
from statistics import median


def split_sample(sample):
    c = sample["controlEvidence"]
    start, end = c["sampleStartedMonotonic"], c["sampleFinishedMonotonic"]
    before, after = c["before"], c["after"]
    if len(before) != 3 or len(after) != 2 or end < start:
        raise ValueError("Invalid control or sample count/timing")

    def span(rows):
        if any(
            not x["healthy"] or x["finishedMonotonic"] < x["startedMonotonic"]
            for x in rows
        ):
            raise ValueError("Invalid control")
        return min(x["startedMonotonic"] for x in rows), max(
            x["finishedMonotonic"] for x in rows
        )

    left, right = span(before), span(after)
    if left[1] > start or right[0] < end:
        raise ValueError("Overlapping sample and controls")
    return left[1] - left[0], end - start, right[1] - right[0]


def measure(path):
    data = json.loads(path.read_text(encoding="utf8"))
    stages = data["stageSeconds"]
    samples = data["samples"]
    pre, primary, post = map(sum, zip(*(split_sample(s) for s in samples)))
    window = stages["probeWindow"]
    if pre + primary + post > window + 0.01:
        raise ValueError("Overlapping samples or mismatched clock")
    return {
        "samples": len(samples),
        "pre": pre,
        "primary": primary,
        "post": post,
        "window": window,
        "cleanup": stages["cleanup"],
        "prePct": 100 * pre / window,
        "controlPct": 100 * (pre + post) / window,
    }


def summarize(snapshot):
    pairs = json.loads((snapshot / "pairs.json").read_text(encoding="utf8"))
    groups = {}
    for row in pairs:
        d = (
            snapshot.parent
            / row["block"]
            / "out"
            / f"case{row['index']:02}"
            / "full-matrix"
        )
        total = 0
        for app in ["teastore", "online-boutique"]:
            m = measure(d / app / "evidence.json")
            total += m["samples"]
            groups.setdefault(row["profile"] + "/" + app, []).append(m)
        if total != row["full"]["attempts"]:
            raise ValueError(d)
    return {
        key: {
            "runs": len(items),
            "medians": {k: round(median(i[k] for i in items), 3) for k in items[0]},
        }
        for key, items in groups.items()
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    summary = summarize(args.snapshot)
    with args.output.open("x", encoding="utf8") as f:
        json.dump(summary, f, indent=2)
