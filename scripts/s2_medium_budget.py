"""Estimate a single medium block from six replayed cases. Never contact a cluster."""
import argparse
import json
import math
from pathlib import Path

from scripts.replay_medium_fragments import replay


def capacity(seconds_left, baseline, pairs, remaining):
    # Pilot maxima plus 10% for variation and 15 min for export and cleanup.
    if not 0 <= remaining <= 18 or seconds_left < 0:
        raise ValueError("Invalid deadline or remaining cases")
    if len(baseline) != 3 or len(pairs) != 6 or not all(
        math.isfinite(v) and v > 0 for v in [*baseline, *pairs]
    ):
        raise ValueError("Expected three baseline and six paired durations")
    warmup = math.ceil(3 * max(baseline) * 1.1)
    trial = math.ceil(max(pairs) * 1.1)
    count = min(remaining, max(0, (seconds_left - warmup - 900) // trial))
    return dict(baselineSeconds=warmup, pairSeconds=trial, reserveSeconds=900,
                count=count, secondsLeft=seconds_left)


def estimate(root, seconds_left, remaining):
    data = replay(root)

    def elapsed(folder):
        return json.loads((folder / "elapsed.json").read_text())["wallSeconds"]

    baseline = [elapsed(root / f"baseline{i}") for i in range(3)]
    pairs = [sum(r["strategyWallSeconds"].values()) + elapsed(root / f"case{i:02d}/restored")
             for i, r in enumerate(data["fragments"])]
    return capacity(seconds_left, baseline, pairs, remaining)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--seconds-left", type=int, required=True)
    parser.add_argument("--remaining", type=int, required=True)
    args = parser.parse_args()
    print(json.dumps(estimate(args.root, args.seconds_left, args.remaining)))
