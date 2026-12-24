"""Estimate command totals with shared controls held fixed, not CI wall time."""
from math import isfinite
from pathlib import Path
import sys

from scripts.replay_ticket_scale import check, replay, save


def timing(row):
    stages = row["stages"]
    check(set(stages) == {"open", "baseline", "restore", "reference", "selected"}, "Stages")
    check(all(isfinite(s["seconds"]) and s["seconds"] > 0 for s in stages.values()), "Duration")
    check(all(stages[k]["exitCode"] == 0 for k in ("open", "baseline", "restore")), "Control failed")
    shared = sum(stages[k]["seconds"] for k in ("open", "baseline", "restore"))
    full, selected = (stages[k]["seconds"] for k in ("reference", "selected"))
    return dict(applicationPods=row["applicationPods"], archive=row["archive"], sha256=row["sha256"],
                sharedSeconds=shared, referenceEstimate=shared+full, selectedEstimate=shared+selected,
                savedSeconds=full-selected, commandReductionPct=100*(1-selected/full),
                estimatedReductionPct=100*(full-selected)/(shared+full))


def estimate(row):
    result = timing(row)
    stages = row["stages"]
    check(stages["reference"]["exitCode"] == stages["selected"]["exitCode"] == 1 and
          row["comparison"]["referenceDrift"] == row["comparison"]["selectedDrift"] ==
          {"r110": "under-permission"}, "Not the paired r110 alert")
    return result


if __name__ == "__main__":
    save(Path(sys.argv[2]), [estimate(row) for row in replay(Path(sys.argv[1]))])
