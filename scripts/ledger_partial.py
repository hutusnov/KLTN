"""One controlled Ledger trial. Only the declared diff varies after both ingress edits."""
from copy import deepcopy
from pathlib import Path
import sys
import time

from scripts.ledger_holdout import generate, plan_relations, model
from scripts.run_synthetic_lab import Trial, CONFIG, RULE, S2, build_plan, steps, measure, endpoints, read, save, check

FAULTS = {"reader-journal-8112": "over-permission", "publisher-vault-8112": "under-permission"}


def prepare():
    single = dict(generate())
    files = deepcopy(single["port-union"])
    tam = files["tam"]
    before = files["before"]["items"]
    files["journal-only"] = single["port-union"]["after"]
    files["vault-only"] = single["peer-intersection"]["after"]
    edits = {x["metadata"]["name"]: x for k in ("journal-only", "vault-only")
             for x in files[k]["items"] if x not in before}
    check(edits.keys() == {"journal-access", "vault-access"}, "Unexpected edits")
    after = [edits.get(x["metadata"]["name"], x) if x["kind"] == "NetworkPolicy" else x for x in before]
    files["after"] = dict(files["before"], items=after)
    files["plan"] = plan_relations(tam, before, after, tam)
    observed = model(after, tam)
    files["static_labels"] = {r["id"]: ("match" if observed[r["id"]] == r["expected"] else
                             "over-permission" if observed[r["id"]] == "allow" else "under-permission")
                              for r in tam["relations"]}
    check({k: v for k, v in files["static_labels"].items() if v != "match"} == FAULTS, "Faults")
    seq = list(steps(files))
    for name in ("journal-only", "vault-only"):
        plan = build_plan(tam, S2, before, files[name]["items"], tam, selection_rule=RULE)
        seq.insert(-1, dict(seq[3], stage=name, declared=name, plan=plan))
    return files, seq


def audit(root):
    files, seq = prepare()
    for k, v in files.items():
        check(read(root / (k + ".json")) == v, k)
    run = read(root / "run.json")
    check(run["config"] == CONFIG, "Config")
    prev, ids, context, rows = run["started"], set(), None, {}
    for step in seq:
        name = step["stage"]
        path = root / name / "synthetic"
        timing = read(path.parent / "synthetic.time.json")
        ev = read(path / "evidence.json")
        check(prev <= timing["start"] < timing["end"] and ev["runId"] not in ids, "Run order")
        ids.add(ev["runId"])
        prev = timing["end"]
        labels, n, inventory = measure(path, files[step["tam"]], step["plan"], files[step["snapshot"]]["items"])
        check(inventory["controlConfig"] == files["controls"], "Controls")
        changed = step["snapshot"] == "after"
        if changed:
            inventory["endpoints"] = endpoints(ev)
            if context is None:
                context = inventory
            check(inventory == context, "Cluster changed")
        if step["strategy"] == S2:
            cmd = timing["cmd"]
            check(Path(cmd[cmd.index("--after")+1]).stem == step.get("declared", "after"), "Declared snapshot")
        expected = {r["id"] for r in files["tam"]["relations"]
                    if "declared" not in step or r["destination"] == name.split("-")[0]}
        check(labels.keys() == expected and n == len(expected), "Scope")
        drift = {k: v for k, v in labels.items() if v != "match"}
        check(drift == ({k: v for k, v in FAULTS.items() if k in expected} if changed else {}), "Mismatch")
        rows[name] = dict(runId=ev["runId"], attempts=n, drift=drift, exitCode=timing["exit"],
                          missed=sorted(FAULTS.keys()-expected) if changed else [])
    return dict(run=run, stages=rows)


if __name__ == "__main__":
    action, output, *args = sys.argv[1:]
    root = Path(output)
    if action == "run":
        revision, config = args
        files, seq = prepare()
        root.mkdir()
        for k, v in files.items():
            save(root / (k + ".json"), v)
        save(root / "run.json", dict(commit=revision, started=time.time(), config=CONFIG))
        trial = Trial(root, files, Path(config).resolve(strict=True))
        trial.preflight()
        for step in seq[:2]:
            trial.transition(step)
            trial.probe(step)
        try:
            trial.transition(seq[2])
            for step in seq[2:-1]:
                trial.probe(step)
        finally:
            trial.transition(seq[-1])
            trial.probe(seq[-1])
        save(root / "verified.json", audit(root))
    else:
        check(action == "audit" and read(root / "verified.json") == audit(root), "Audit")
