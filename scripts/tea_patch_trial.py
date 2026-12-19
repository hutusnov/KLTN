"""Verify a frozen paired grant in a fresh TeaStore kind lab, with separate scope checks."""
from pathlib import Path
import subprocess
import sys
import time

from netpolguard.probe_planner import build_plan
from netpolguard.remediation.snapshot import assess
from netpolguard.tam import validate_tam
from scripts.tea_patch_screen import proposals
from scripts.tea_recommender_trial import (CONFIG, DOCS, TeaTrial, check, inputs, measure, read, save, steps)


def prepare():
    files = inputs()
    sources = read(DOCS / "tea-patch-delta.json")["comparisons"]["both"]["lostOutsideTam"]
    target = "teastore-recommender"
    tam = files["tam"]
    check(len(set(sources)) == len(sources) == 5 and not any(
        r["destination"] == target and r["source"] in sources for r in tam["relations"]), "Diagnostic overlap")
    files["extra"] = dict(tam, metadata=dict(name="teastore-extra", revision="1"), relations=[
        dict(id=f"extra-{i}", source=name, destination=target, protocol="TCP", port=8080, expected="allow")
        for i, name in enumerate(sources)])
    check(not validate_tam(files["extra"]), "Invalid diagnostic TAM")
    opened, base, fault, _, restore = list(steps(files))
    fixed = dict(fault, stage="fixed", snapshot="patched")
    rollback = dict(fault, stage="rollback")

    def extra(stage):
        return dict(stage, stage=stage["stage"] + "-extra", tam="extra", plan=build_plan(files["extra"]))

    return files, [opened, base, extra(base), fault, extra(fault), fixed, extra(fixed),
                   rollback, restore, extra(restore)]


def bind(root, files):
    folder = root / "reference/synthetic"
    tam, oam = files["tam"], read(folder / "oam.json")
    docs = files["after"]["items"]
    old, = [x for x in docs if x["metadata"]["name"] == "app-teastore-recommender"]
    proposal = dict(proposals(tam, oam, old))["both"]
    verdict = assess(tam, oam, read(folder / "evidence.json"), proposal)
    check(verdict["status"] == "prepared-unverified" and verdict["resolvedAlerts"] == ["r008", "r013"]
          and proposal["afterSha256"] == read(DOCS / "tea-patch-screens.json")["both"]["afterSha256"],
          "Unexpected proposal")
    files["patched"] = dict(files["after"], items=[proposal["after"] if obj == old else obj for obj in docs])
    return proposal


def replay(root):
    files, sequence = prepare()
    proposal = bind(root, files)
    check(proposal == read(root / "proposal.json"), "Proposal mismatch")
    for key, value in files.items():
        check(read(root / (key + ".json")) == value, key)
    rows, seen, inventories, snapshots = {}, set(), {}, {}
    last_end = 0
    for step in sequence:
        name = step["stage"]
        path = root / name / "synthetic"
        labels, count, inv = measure(path, files[step["tam"]], step["plan"], files[step["snapshot"]]["items"])
        timing = read(root / name / "synthetic.time.json")
        check(last_end <= timing["start"] < timing["end"], "Unexpected stage order")
        last_end = timing["end"]
        if name.endswith("-extra"):
            check(snapshots[name[:-6]] == inv, "Different scope check context")
        else:
            snapshots[name] = inv
        run = read(path / "evidence.json")["runId"]
        check(run not in seen and inv["controlConfig"] == files["controls"], name)
        seen.add(run)
        identity = (inv["originalInventory"], inv["controlInventory"], inv["policySnapshot"]["namespaceLabels"])
        group = step["tam"]
        check(inventories.setdefault(group, identity) == identity, "Inventory changed")
        if name in ("reference", "rollback"):
            check(labels == files["static_labels"], "Expected both faults")
        elif name != "fixed-extra" and name != "reference-extra":
            check(set(labels.values()) == {"match"}, name)
        rows[name] = dict(runId=run, attempts=count, relations=len(labels),
                          drift={k: v for k, v in labels.items() if v != "match"},
                          exitCode=read(path / "report.json")["exitCode"],
                          seconds=read(root / name / "elapsed.json")["wallSeconds"])
    return dict(run=read(root / "run.json"), afterSha256=proposal["afterSha256"], stages=rows,
                humanReviewRequired=True, method="paired-rule")


def execute(root, config):
    files, seq = prepare()
    root.mkdir()
    for k, v in files.items():
        save(root / (k + ".json"), v)
    save(root / "run.json", dict(commit=subprocess.check_output(["git", "rev-parse", "HEAD"],
         text=True).strip(), started=time.time(), config=CONFIG))
    trial = TeaTrial(root, files, config)
    trial.preflight()
    for step in seq[:3]:
        if step["tam"] != "extra":
            trial.transition(step)
        labels, _, _ = trial.probe(step)
        check(set(labels.values()) == {"match"}, "Unexpected baseline")
    try:
        trial.transition(seq[3])
        trial.probe(seq[3])
        proposal = bind(root, files)
        save(root / "proposal.json", proposal)
        save(root / "patched.json", files["patched"])
        trial.probe(seq[4])
        try:
            trial.transition(seq[5])
            trial.probe(seq[5])
            trial.probe(seq[6])
        finally:
            trial.transition(seq[7])
            trial.probe(seq[7])
    finally:
        trial.transition(seq[8])
        trial.probe(seq[8])
        trial.probe(seq[9])
    save(root / "verified.json", replay(root))


if __name__ == "__main__":
    root = Path(sys.argv[1])
    if len(sys.argv) == 3:
        execute(root, Path(sys.argv[2]).resolve(strict=True))
    else:
        check(replay(root) == read(root / "verified.json"), "Replay mismatch")
