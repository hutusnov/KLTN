"""Check CLI confirmation evidence, shared limits and the surrounding control phases."""
from pathlib import Path
import sys

from netpolguard.runtime.confirmation import remaining, same_context
from scripts.run_overlap_retry import CONFIG, check, inputs, measure, read, save, steps, verify_cli


def audit(root, split, unreported=False):
    files = inputs(split, unreported)
    for key, value in files.items():
        check(read(root / (key + ".json")) == value, key)
    run = read(root / "run.json")
    check(run["config"] == CONFIG, "Wrong config")
    sequence = list(steps(files))
    for i in (0, 1, 4):
        step = sequence[i]
        stage = step["stage"]
        labels, count, inv = measure(root / stage / "synthetic", files[step["tam"]],
                                     step["plan"], files[step["snapshot"]]["items"])
        check(count == len(labels) == 9 and set(labels.values()) == {"match"}, stage)
        check(inv["controlConfig"] == files["controls"], stage)
    verify_cli(root, files)
    folder = root / "confirmation"
    first, second = (read(folder / name / "evidence.json") for name in ("selected", "full"))
    check(same_context(first, second) and first["controlConfig"] == files["controls"], "Context changed")
    keys = ("maxProbePods", "maxMeasurementAttempts", "maxTotalAttempts")
    limits = remaining(read(folder / "selected/report.json"), first)
    check(limits == tuple(second["safetyBudget"][k] for k in keys), "Budget reset")
    cli = read(root / "cli-time.json")
    a, b = (read(folder / (s + ".time.json"))["elapsed"] for s in ("selected", "full"))
    wall = read(folder / "elapsed.json")["wallSeconds"]
    check(cli["exit"] == int(unreported) and 0 < a+b <= wall <= cli["elapsed"], "Timing or exit")
    return dict(**run, **({"appliedLabels": files["expectedApplied"]} if unreported else {}),
                decision=read(folder / "decision.json"), remainingLimits=dict(zip(keys, limits)),
                seconds=dict(selected=a, full=b, internal=wall, process=cli["elapsed"]))


if __name__ == "__main__":
    single, split, output = map(Path, sys.argv[1:4])
    check(sys.argv[4:] in ([], ["--unreported"]), "Unknown option")
    mode = bool(sys.argv[4:])
    result = dict(single=audit(single, False, mode), split=audit(split, True, mode))
    check(result["single"]["commit"] == result["split"]["commit"], "Revision mismatch")
    save(output, result)
