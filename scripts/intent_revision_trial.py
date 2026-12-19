"""Counterfactual intent revisions written before any measurement on isolated kind."""
from copy import deepcopy
from pathlib import Path
import subprocess
import sys
import time

from scripts.run_overlap_retry import inputs
from scripts.run_synthetic_lab import (Trial, CONFIG, S2, RULE, FULL, build_plan, check, read, save,
                                       steps, measure, endpoints)


def prepare(layout):
    check(layout in ("single", "split"), layout)
    f = inputs(layout == "split", True)
    base = list(steps(f))
    f["revised"] = deepcopy(f["tam"])
    f["revised"]["metadata"]["revision"] = "2"
    changes = {"client-beta-80": "deny", "client-beta-81": "allow"}
    for r in f["revised"]["relations"]:
        if r["id"] in changes:
            check(r["expected"] != changes[r["id"]], "Unexpected initial intent")
            r["expected"] = changes[r["id"]]
    f["migrated"] = deepcopy(f["before"])
    policy, = [obj for obj in f["migrated"]["items"] if obj["kind"] == "NetworkPolicy"
               and obj["metadata"]["name"].endswith("-two")]
    check(policy["spec"]["ingress"][0]["ports"] == [{"protocol": "TCP", "port": 8080}], "Initial port")
    policy["spec"]["ingress"][0]["ports"][0]["port"] = 8081
    files = {k: f[k] for k in ("before", "migrated", "tam", "revised", "controls", "opened", "open_tam")}

    def pair(snapshot):
        result = []
        for strategy in (FULL, S2):
            plan = build_plan(f["revised"]) if strategy == FULL else build_plan(
                f["revised"], S2, f["before"]["items"], f[snapshot]["items"], f["tam"], selection_rule=RULE)
            result.append(dict(stage=snapshot + "-" + strategy, snapshot=snapshot, tam="revised",
                               strategy=strategy, declared=snapshot, remove=[], plan=plan))
        return result if layout == "single" else result[::-1]

    old = dict(base[1], stage="old-intent", snapshot="migrated", remove=[])
    return files, [*base[:2], *pair("before"), old, *pair("migrated"), dict(base[4], remove=[])]


def replay(root, layout):
    files, seq = prepare(layout)
    for key, value in files.items():
        check(read(root / (key + ".json")) == value, key)
    rows, seen, contexts = {}, set(), {}
    last = 0
    for step in seq:
        stage = step["stage"]
        folder = root / stage
        path = folder / "synthetic"
        timing = read(folder / "synthetic.time.json")
        check(last <= timing["start"] < timing["end"], "Order changed")
        last = timing["end"]
        labels, n, inventory = measure(path, files[step["tam"]], step["plan"], files[step["snapshot"]]["items"])
        evidence = read(path / "evidence.json")
        check(len(labels) == n == 9 and inventory["controlConfig"] == files["controls"], "Scope mismatch")
        check(evidence["runId"] not in seen, "Repeated run")
        seen.add(evidence["runId"])
        if stage != "restore":
            context = (inventory, endpoints(evidence))
            check(contexts.setdefault(step["snapshot"], context) == context, "Changed context")
        drift = {k: v for k, v in labels.items() if v != "match"}
        if stage in ("open", "baseline", "restore"):
            check(not drift, stage)
        if step["strategy"] == S2:
            check(step["plan"]["fallbackReason"] == "tam-changed", "No full fallback")
        rows[stage] = dict(runId=evidence["runId"], attempts=n, exitCode=timing["exit"],
                           drift=drift, fallback=step["plan"]["fallbackReason"])
    return dict(run=read(root / "run.json"), stages=rows)


def execute(root, layout, config):
    files, seq = prepare(layout)
    root.mkdir()
    for key, value in files.items():
        save(root / (key + ".json"), value)
    save(root / "run.json", dict(commit=subprocess.check_output(["git", "rev-parse", "HEAD"],
         text=True).strip(), started=time.time(), config=CONFIG))
    trial = Trial(root, files, config)
    trial.preflight()
    for step in seq[:2]:
        trial.transition(step)
        trial.probe(step)
    try:
        for step in seq[2:-1]:
            if step["stage"] == "old-intent":
                trial.transition(step)
            trial.probe(step)
    finally:
        trial.transition(seq[-1])
        trial.probe(seq[-1])
    save(root / "verified.json", replay(root, layout))


if __name__ == "__main__":
    layout, path, *opts = sys.argv[1:]
    root = Path(path)
    if opts:
        execute(root, layout, Path(opts[0]).resolve(strict=True))
    else:
        check(replay(root, layout) == read(root / "verified.json"), "Replay mismatch")
