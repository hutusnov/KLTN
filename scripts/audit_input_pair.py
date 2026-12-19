"""Check that paired commands differ only in input snapshot and output location."""
from datetime import datetime
from pathlib import Path
import sys

from scripts.audit_cli_confirmation import audit
from scripts.run_overlap_retry import check, read, save, inputs, verify_pair


def normalize(command, after, output):
    result = list(command)
    for flag, name in (("--after", after), ("--output", output)):
        check(result.count(flag) == 1, flag)
        pos = result.index(flag) + 1
        path = Path(result[pos])
        check(path.name == name, flag)
        result[pos] = str(path.parent)
    return result


def replay(root, split):
    result = audit(root, split, True)
    files = inputs(split, True)
    verify_pair(root, files)
    order = ["cli", "reported"] if split else ["reported", "cli"]
    check(read(root / "commandOrder.json") == order and
          read(root / "order.json") == ["open", "baseline", *order, "restore"], "Order")
    commands = [normalize(read(root / (name + "-command.json")), after, out)
                for name, after, out in (("cli", "after.json", "confirmation"),
                                          ("reported", "applied.json", "reported"))]
    check(commands[0] == commands[1] and "--confirm-partial" in commands[0], "Other command changes")
    times = {}
    for name, path in (("cli", "confirmation"), ("reported", "reported")):
        t = read(root / (name + "-time.json"))
        check(t["exit"] == 1 and t["elapsed"] >= read(root / path / "elapsed.json")["wallSeconds"] > 0, name)
        times[name] = t["elapsed"]
    selected = ["reported/selected", "confirmation/selected", "confirmation/full"]
    if split:
        selected = selected[1:] + selected[:1]
    phases = ["open/synthetic", "baseline/synthetic", *selected, "restore/synthetic"]
    starts = [datetime.fromisoformat(read(root / phase / "evidence.json")["runStartedAt"]) for phase in phases]
    check(all(a < b for a, b in zip(starts, starts[1:])), "Start times")
    return dict(commit=result["commit"], started=result["started"], config=result["config"],
                commandOrder=order, drift={k: v for k, v in result["appliedLabels"].items() if v != "match"},
                incomplete=dict(seconds=times["cli"], decision=result["decision"], attempts=[4, 9]),
                complete=dict(seconds=times["reported"], decision=read(root / "reported/decision.json"),
                              attempts=[8]))


if __name__ == "__main__":
    a, b, out = map(Path, sys.argv[1:])
    result = dict(single=replay(a, False), split=replay(b, True))
    check(result["single"]["commit"] == result["split"]["commit"], "Revision mismatch")
    save(out, result)
