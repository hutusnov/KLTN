"""Paired full-matrix comparison on one disposable kind cluster per case."""
import json
from pathlib import Path
import subprocess
import sys
import time

from scripts.run_synthetic_lab import FULL, build_plan, index
from scripts.witness_trial import (CASES, CONFIG, DOCS, TeaTrial, check, classify,
                                   endpoints, measure, prepare, read, save, setup)


def paired(case):
    files = setup(case)
    app, mutation = CASES[case]
    plan = prepare("small")
    key = app + "/" + mutation
    ns, = {w["namespace"] for w in files["tam"]["workloads"]}
    for stage, source in (("before", plan["before"]), ("after", plan["cases"][key]["after"])):
        common = [o for o in files[stage]["items"] if o["kind"] != "NetworkPolicy"]
        policies = [o for o in source if o["kind"] == "NetworkPolicy" and o["metadata"]["namespace"] == ns]
        files["separate_" + stage] = dict(files[stage], items=common + policies)
    prediction = read(DOCS / "rq1-witness-sensitivity.json")["cases"][key]["withWitness"]
    check(not classify(files["separate_before"]["items"], files["tam"]), "Separate baseline")
    check(classify(files["separate_after"]["items"], files["tam"]) == prediction, "Separate mutation")
    files["predictions"] = dict(separate=prediction, attached=classify(files["after"]["items"], files["tam"]))
    return files


def schedule(files, attached_first):
    stages = [("open", "opened")]
    order = ["separate", "attached"]
    for mode in (order[::-1] if attached_first else order):
        prefix = "separate_" if mode == "separate" else ""
        for stage in ("baseline", "mutation", "restore"):
            stages.append((mode + "_" + stage, prefix + ("after" if stage == "mutation" else "before")))
    previous = {}
    for name, snapshot in stages:
        current = index(files[snapshot]["items"])
        tam = "open_tam" if name == "open" else "tam"
        yield dict(stage=name, snapshot=snapshot, tam=tam, strategy=FULL,
                   plan=build_plan(files[tam]), remove=sorted(previous.keys() - current.keys()))
        previous = current


def identity(ev):
    return ev["originalInventory"], ev["controlInventory"], endpoints(ev)


def verify(root, files, seq):
    for key, value in dict(files, sequence=seq).items():
        check(read(root / (key + ".json")) == json.loads(json.dumps(value)), key)
    seen, rows, last, context = set(), {}, 0, None
    for step in seq:
        name = step["stage"]
        path = root / name / "synthetic"
        ev = read(path / "evidence.json")
        stamp = read(path.parent / "synthetic.time.json")
        check(last <= stamp["start"] < stamp["end"], "Order")
        last = stamp["end"]
        obs, n, inv = measure(path, files[step["tam"]], step["plan"], files[step["snapshot"]]["items"])
        check(ev["effectiveConfig"] == CONFIG and inv["controlConfig"] == files["controls"], name)
        check(ev["runId"] not in seen and len(ev["cleanup"]) == ev["safetyBudget"]["probePods"] > 0
              and all(p["deleted"] for p in ev["cleanup"]), "Run or cleanup")
        seen.add(ev["runId"])
        if context is None:
            context = identity(ev)
        check(context == identity(ev), "Endpoint change")
        drift = {k: v for k, v in obs.items() if v != "match"}
        check(set(obs) == {r["id"] for r in files[step["tam"]]["relations"]}, "Coverage")
        check(stamp["exit"] == int(bool(drift)), "Exit")
        check(name.endswith("_mutation") or not drift, "Baseline or restoration")
        rows[name] = dict(attempts=n, drift=drift, runId=ev["runId"], seconds=stamp["elapsed"])
    actual = {m: rows[m + "_mutation"]["drift"] for m in files["predictions"]}
    return dict(stages=rows, observed=actual, matchesPrediction=actual == files["predictions"])


if __name__ == "__main__":
    case, output, config = sys.argv[1:]
    root = Path(output)
    files = paired(case)
    seq = list(schedule(files, case in ("tea-target-mismatch", "shop-missing-app-policy")))
    root.mkdir()
    for key, value in dict(files, sequence=seq).items():
        save(root / (key + ".json"), value)
    save(root / "run.json", dict(case=case, started=time.time(), config=CONFIG,
         commit=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()))
    trial = TeaTrial(root, files, Path(config).resolve(strict=True))
    trial.preflight()
    for step in seq:
        trial.transition(step)
        labels, _, _ = trial.probe(step)
        if not step["stage"].endswith("_mutation"):
            check(set(labels.values()) == {"match"}, step["stage"])
    save(root / "verified.json", verify(root, files, seq))
