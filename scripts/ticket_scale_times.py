"""Account for measured time inside each scale command without double counting."""
from math import isfinite
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from scripts.replay_ticket_scale import replay, unpack, check, read, save
from scripts.ticket_groups import DOCS

PREP = ("workloadReadiness", "preflight", "createProbePods", "probeReadinessAndPolicy")
RUNTIME = (*PREP, "probeWindow", "stabilityChecks", "cleanup")


def breakdown(command, evidence):
    stages = evidence["stageSeconds"]
    check(set(stages) == {*RUNTIME, "oamAndDiff"}, "Unknown timing scope")
    check(all(isfinite(x) and x >= 0 for x in [command, *stages.values()]) and command > 0, "Invalid time")
    check(abs(sum(stages[k] for k in RUNTIME) - evidence["totalDurationSeconds"]) <= 0.00051,
          "Runtime total")
    check(0 < evidence["durationSeconds"] <= stages["probeWindow"] + 0.00051, "Probe duration")
    check(sum(stages.values()) <= command, "Command shorter than recorded stages")
    return dict(command=command, preparation=sum(stages[k] for k in PREP),
                probing=stages["probeWindow"], cleanup=stages["cleanup"],
                checksAndDiff=stages["stabilityChecks"] + stages["oamAndDiff"],
                residual=command - sum(stages.values()), stages=stages)


def analyze(archives):
    rows = replay(archives)
    check(rows == read(DOCS / "ticket-scale.json"), "Replay mismatch")
    report = []
    for row in rows:
        with TemporaryDirectory() as tmp:
            unpack(archives / row["archive"], Path(tmp), row["sha256"])
            times = {}
            for key, summary in row["stages"].items():
                folder = Path(tmp) / "trial" / key
                log = read(folder / "synthetic.time.json")
                check(abs(log["end"] - log["start"] - summary["seconds"]) < 0.1, "Wall time")
                times[key] = breakdown(summary["seconds"], read(folder / "synthetic/evidence.json"))
            full, s2 = times["reference"], times["selected"]
            report.append(dict(applicationPods=row["applicationPods"], archive=row["archive"],
                               commandSavingPercent=row["savingPercent"],
                               probeSavingPercent=100 * (1 - s2["probing"] / full["probing"]),
                               selectedCleanupPercent=100 * s2["cleanup"] / s2["command"],
                               times=times))
    return report


if __name__ == "__main__":
    archives, output = map(Path, sys.argv[1:])
    check(not output.exists(), "Fresh output required")
    save(output, analyze(archives))
