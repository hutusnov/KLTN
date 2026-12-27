"""Isolated kind sensitivity trial for the placement of witness ingress rules."""
from pathlib import Path
import subprocess
import sys
import time

from scripts.rq1_witness_variant import attach, classify, diagnostics, prepare, DOCS
from scripts.tea_recommender_trial import (inputs, TeaTrial, CONFIG, read, save, check, steps,
                                           measure, endpoints, plan_relations, differences)

CASES = {prefix + "-" + change: (app, change)
         for prefix, app in (("tea", "teastore"), ("shop", "online-boutique"))
         for change in ("target-mismatch", "missing-app-policy")}


def setup(case):
    app, change = CASES[case]
    key = app + "/" + change
    files = inputs(app == "online-boutique")
    plan = prepare("small")
    data = plan["inputs"][app]
    tam = files["tam"]
    check(tam == data["tam"], "Different TAM")
    ns, = {w["namespace"] for w in tam["workloads"]}
    names = {o["metadata"]["name"] for o in data["baseline"]["items"]}
    def policies(items):
        return {o["metadata"]["name"]: o for o in items
                if o["kind"] == "NetworkPolicy" and o["metadata"]["namespace"] == ns}
    original = files["before"]["items"]
    check(policies(original) == policies(plan["before"]), "Unexpected baseline")
    after = policies(plan["cases"][key]["after"])
    changed = [o for o in original if o["kind"] != "NetworkPolicy"] + list(after.values())
    for stage, objects in (("before", original), ("after", changed)):
        files[stage] = dict(files["before"], items=attach(objects, ns, names))
        check(not classify(files[stage]["items"], diagnostics(tam)), "Witness blocked")
    old, new = [files[k]["items"] for k in ("before", "after")]
    predicted = read(DOCS / "rq1-witness-variant.json")["cases"][key]
    check(not classify(old, tam) and classify(new, tam) == predicted["drift"], "Wrong projection")
    files["static_labels"] = {r["id"]: predicted["drift"].get(r["id"], "match") for r in tam["relations"]}
    files["plan"] = plan_relations(tam, old, new, tam)
    check(files["plan"]["selected"] == predicted["selected"], "Unexpected plan")
    return files


def audit(root, case, files):
    for key, value in files.items():
        check(read(root / (key + ".json")) == value, key)
    seq = list(steps(files))
    rows, contexts, labels, seen = {}, {}, {}, set()
    last = 0
    for i in (0, 1, 3, 2, 4):
        step = seq[i]
        name = step["stage"]
        path = root / name / "synthetic"
        timing = read(path.parent / "synthetic.time.json")
        check(last <= timing["start"] < timing["end"], "Timing")
        last = timing["end"]
        obs, count, inv = measure(path, files[step["tam"]], step["plan"], files[step["snapshot"]]["items"])
        ev = read(path / "evidence.json")
        check(ev["runId"] not in seen and ev["effectiveConfig"] == CONFIG and
              inv["controlConfig"] == files["controls"], name)
        seen.add(ev["runId"])
        check(len(ev["cleanup"]) == ev["safetyBudget"]["probePods"] > 0 and
              all(p["deleted"] for p in ev["cleanup"]), "Cleanup")
        contexts[name] = (inv, endpoints(ev))
        labels[name] = obs
        drift = {k: v for k, v in obs.items() if v != "match"}
        if i not in (2, 3):
            check(not drift and len(obs) == len(files["tam"]["relations"]), name)
        check(timing["exit"] == int(bool(drift)), "Exit code")
        rows[name] = dict(attempts=count, runId=ev["runId"], drift=drift, seconds=timing["elapsed"])
    check(contexts["selected"] == contexts["reference"], "Context changed")
    diff = differences(labels["reference"], labels["selected"])
    check(all(read(root / "comparison.json")[k] == v for k, v in diff.items()), "Comparison")
    return dict(run=read(root / "run.json"), stages=rows, comparison=diff,
                matchesPrediction=labels["reference"] == files["static_labels"])


if __name__ == "__main__":
    case, output, config = sys.argv[1:]
    root = Path(output)
    files = setup(case)
    root.mkdir()
    for name, value in files.items():
        save(root / (name + ".json"), value)
    seq = list(steps(files))
    save(root / "sequence.json", seq)
    save(root / "run.json", dict(case=case, started=time.time(), config=CONFIG,
         commit=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()))
    TeaTrial(root, files, Path(config).resolve(strict=True)).execute(seq, selected_first=True)
    save(root / "verified.json", audit(root, case, files))
