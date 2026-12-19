"""Replay one complete overlap control without access to the cluster."""
from pathlib import Path
import sys

from scripts.audit_s2_pair import measure
from scripts.run_overlap_retry import CONFIG, check, generate, partial, read, save, steps
from scripts.s2_endpoint_identity import endpoints


def timing(t, first, second):
    a, b, c, d = (t[k] for k in ("start", "selectedEnd", "retry", "finish"))
    check(0 < a < b <= c < d and 0 < first <= (b-a)/1e9 and 0 < second <= (d-c)/1e9,
          "Invalid time windows")
    return dict(selectedCLI=first, fullCLI=second, total=(d-a)/1e9,
                outsideCLI=(d-a)/1e9-first-second, decisionCheck=(c-b)/1e9)


def replay(root, split):
    files = dict(generate(split))["overlap"]
    run = read(root / "run.json")
    check(run["config"] == CONFIG, "Config mismatch")
    for key, expected in files.items():
        check(read(root / (key + ".json")) == expected, key)
    sequence = list(steps(files))
    order = [sequence[i]["stage"] for i in (0, 1, 3, 2, 4)]
    check(read(root / "order.json") == order, "Order mismatch")
    wall, inventories = {}, {}
    last = 0
    for i in (0, 1, 3, 2, 4):
        step = sequence[i]
        stage = step["stage"]
        path = root / stage / "synthetic"
        labels, count, inv = measure(path, files[step["tam"]], step["plan"],
                                     files[step["snapshot"]]["items"])
        inv["endpointIdentities"] = endpoints(read(path / "evidence.json"))
        check(inv["controlConfig"] == files["controls"], stage)
        inventories[stage] = inv
        log = read(path.parent / "synthetic.time.json")
        check(last <= log["start"] < log["end"] and log["elapsed"] > 0, stage)
        last = log["end"]
        wall[stage] = log["elapsed"]
        report = read(path / "report.json")
        check(log["exit"] == report["exitCode"] == (3 if i == 3 else 0), stage)
        if i == 3:
            partial(report, labels)
            check(count == 4 and sorted(labels) == files["plan"]["selected"], stage)
        else:
            check(count == len(labels) == 9 and set(labels.values()) == {"match"}, stage)
    check(inventories["selected"] == inventories["reference"], "Identity changed")
    seconds = timing(read(root / "timing.json"), wall["selected"], wall["reference"])
    return dict(**run, order=order, exitCodes=[0, 0, 3, 0, 0], seconds=seconds,
                selected=files["plan"]["selected"], fullMatches=9)


if __name__ == "__main__":
    a, b, output = map(Path, sys.argv[1:])
    data = dict(single=replay(a, False), split=replay(b, True))
    check(data["single"]["commit"] == data["split"]["commit"], "Mixed revisions")
    save(output, data)
