"""Run identical applied policies with two incomplete and one complete S2 input."""
from pathlib import Path
import subprocess
import sys
import time

from scripts.run_synthetic_lab import (Trial, generate, steps, build_plan, S2, RULE, CONFIG,
                                       check, measure, endpoints, read, save)
from scripts.replay_partial_inputs import DOCS


def prepare(layout):
    check(layout in ("single", "split"), layout)
    files = dict(generate(layout == "split"))["combined"]
    base = list(steps(files))
    before = files["before"]["items"]
    after = files["after"]["items"]
    for name, direction in (("ingress-only", "Ingress"), ("egress-only", "Egress")):
        items = list(before)
        for obj in after:
            if obj not in before and obj["spec"]["policyTypes"] == [direction]:
                items = [x for x in items if x["metadata"] != obj["metadata"]] + [obj]
        files[name] = dict(files["after"], items=items)
    middle = [base[2], base[3]]
    for name in ("ingress-only", "egress-only"):
        plan = build_plan(files["tam"], S2, before, files[name]["items"], files["tam"], selection_rule=RULE)
        middle.append(dict(base[3], stage=name, declared=name, plan=plan))
    if layout == "split":
        middle.reverse()
    return files, base[:2] + middle + base[4:]


def audit(root, layout):
    files, sequence = prepare(layout)
    for key, value in files.items():
        check(read(root / (key + ".json")) == value, key)
    expected = read(DOCS / "s2-partial-inputs.json")["layouts"][layout]
    rows, context = {}, None
    for step in sequence:
        name = step["stage"]
        folder = root / name
        path = folder / "synthetic"
        labels, count, inventory = measure(path, files[step["tam"]], step["plan"],
                                           files[step["snapshot"]]["items"])
        inventory["endpointIdentities"] = endpoints(read(path / "evidence.json"))
        timing = read(folder / "synthetic.time.json")
        check(count == len(labels) and inventory["controlConfig"] == files["controls"], name)
        changed = step["snapshot"] == "after"
        check(timing["exit"] == read(path / "report.json")["exitCode"] == int(changed), name)
        drift = {k: v for k, v in labels.items() if v != "match"}
        if changed:
            if context is None:
                context = inventory
            check(context == inventory, "Changed context")
            if step["strategy"] == S2:
                cmd = timing["cmd"]
                check(Path(cmd[cmd.index("--after")+1]).stem == step.get("declared", "after"), name)
                predicted = expected["complete" if name == "selected" else name]
                check(sorted(labels) == predicted["selected"] and drift == predicted["visible"], name)
            else:
                check(count == 9 and labels == files["static_labels"], name)
        else:
            check(count == 9 and not drift, name)
        rows[name] = dict(attempts=count, drift=drift, exitCode=timing["exit"], seconds=timing["elapsed"])
    return dict(run=read(root / "run.json"), order=list(rows), stages=rows)


if __name__ == "__main__":
    layout, output, config = sys.argv[1:]
    root = Path(output)
    files, sequence = prepare(layout)
    root.mkdir()
    for name, obj in files.items():
        save(root / (name + ".json"), obj)
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    save(root / "run.json", dict(commit=sha, started=time.time(), config=CONFIG))
    trial = Trial(root, files, Path(config).resolve(strict=True))
    trial.preflight()
    for step in sequence[:2]:
        trial.transition(step)
        trial.probe(step)
    try:
        trial.transition(sequence[2])
        for step in sequence[2:-1]:
            trial.probe(step)
    finally:
        trial.transition(sequence[-1])
        trial.probe(sequence[-1])
    save(root / "verified.json", audit(root, layout))
