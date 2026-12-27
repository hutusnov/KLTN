"""Account for overlapping controls in one full-matrix measurement."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path

from scripts.bind_rq3_sandbox import check, read, replay


def union_seconds(intervals):
    end, duration = 0, 0
    for start, stop in sorted(intervals):
        check(math.isfinite(start) and math.isfinite(stop) and 0 <= start <= stop, "Invalid clock")
        duration += max(0, stop - max(start, end))
        end = max(end, stop)
    return duration


def describe(root):
    data = read(root / "evidence.json")
    report = replay(read(root / "tam.json"), root)
    groups = data["sourceControls"]
    check(len(groups) == report["summary"]["attemptCount"] and
          len({g["id"] for g in groups}) == len(groups) and
          groups == [s["controlEvidence"] for s in data["samples"]], "Control coverage mismatch")
    controls, primary = [], []
    counts = Counter()
    for group in groups:
        primary.append((group["sampleStartedMonotonic"], group["sampleFinishedMonotonic"]))
        for side in ("before", "after"):
            for item in group[side]:
                controls.append((item["startedMonotonic"], item["finishedMonotonic"]))
                counts[item["kind"]] += 1
    window = data["stageSeconds"]["probeWindow"]
    elapsed = union_seconds(controls + primary)
    check(elapsed <= window + 0.001, "Intervals exceed window")
    return dict(run=report["runId"], config=data["effectiveConfig"], total=data["totalDurationSeconds"],
                window=window, primaryCount=len(primary), controls=dict(counts),
                controlSeconds=union_seconds(controls), primarySeconds=union_seconds(primary),
                overlapSeconds=max(0, union_seconds(controls) + union_seconds(primary) - elapsed),
                otherWindowSeconds=max(0, window - elapsed))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("measurement", type=Path)
    args = parser.parse_args()
    print(json.dumps(describe(args.measurement), indent=2))
