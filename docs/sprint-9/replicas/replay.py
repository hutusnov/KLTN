"""Audit archived kind measurements, then vary only the planner's view of API Pods."""
from pathlib import Path
import argparse
import hashlib
import json
import tempfile
import zipfile

from scripts.audit_multinode import audit, snapshot
from netpolguard.probe_planner.relation_pilot import plan_relations

RUNS = {
    "50627749355": ("spread-api", "bc1e52e342072f4b3c9c365a8b15128cc129b349c1c8e1f00f2bb0a290eeea21"),
    "50629282661": ("one-api", "d5fd55990884a9415d0bf3463840cad5b09aa341d49bdf6b07e954729c1679dc"),
    "50630682402": ("one-api", "96bbcc1fb9be903fb731a6d697d9bcb132d49039f5d8faed3823e7aa5317c9f4"),
}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def read(p):
    return json.loads(p.read_bytes())


def subset(tam, inv, worker):
    pods = [p for p in inv["api"] if p["node"] == worker]
    require(len(pods) == 1, "ambiguous API worker")
    expected = {w["id"] for w in tam["workloads"]}
    require(expected == set(inv) and len(inv["api"]) == 2, "incomplete inventory")
    return {**inv, "api": pods}


def select(fixture, name, tam, inv, workers, observed):
    ids = sorted(r['id'] for r in tam['relations'])
    before, after = [snapshot(fixture, s)["items"] for s in ("baseline", name)]
    views = {"template":None, "both":inv, "A":subset(tam, inv, workers[0]),
             "B":subset(tam, inv, workers[1]), "noAPI":{**inv, "api":[]}}
    plans = {}
    for view, data in views.items():
        decision = plan_relations(tam, before, after, tam, inventory=data)
        selected = decision["selected"]
        require(not decision["runtimeExecuted"] and decision["ciVerdict"] == "not-evaluated", "verdict")
        require(sorted(selected + decision["untested"]) == ids, "scope accounting")
        plans[view] = dict(selected=selected, fallback=decision["fallbackReason"],
                           outsideSelection=sorted(set(observed) - set(selected)))
    return plans


def analyze(root, run):
    layout, sha = RUNS[run]
    trial = root / "trial"
    replay = audit(trial / "inputs", trial)
    require(replay == read(root / "replay.json") and replay["allMatched"], "audit disagreement")
    fixture = trial / "inputs" / layout
    workers = read(trial / "inputs/manifest.json")[layout]["expectedNodes"]["api"]
    require(len(set(workers)) == len(workers) == 2, "expected two workers")
    rows = {}
    for name, row in replay["stages"][layout].items():
        path = trial / layout / name
        inv = read(path / "evidence.json")["originalInventory"]
        tam = read(path / "tam.json")
        ids = sorted(r["id"] for r in tam["relations"])
        require(len(ids) == 3 and set(row["byNode"]) == set(workers), "unexpected scope")
        record = dict(runId=row["run"], startedAt=row["startedAt"], full=row["observed"],
                      byReplica={k:row["byNode"][w] for k,w in zip("AB",workers)})
        rows[name] = record
        if name not in ("blocked", "open"):
            require(not any(row["byNode"].values()), "baseline or restoration drift")
            continue
        record["plannerInput"] = {k:[{field:pod[field] for field in ("node","labels","namespace")}
                                       for pod in pods] for k,pods in inv.items()}
        plans = select(fixture, name, tam, record["plannerInput"], workers, row["observed"])
        record["offlinePlans"] = plans
        if "guard" in row:
            guard = row["guard"]
            require(guard["selected"] == plans["template"]["selected"] and
                    guard["missing"] == plans["both"]["selected"] and guard["exitCode"] == 3,
                    "guard mismatch")
            record["measuredGuard"] = guard
    return dict(sha256=sha, layout=layout, workers=workers, mainAttempts=replay["mainAttempts"],
                controls=replay["controlAttempts"], stages=rows)


def archive(path, run):
    with path.open("rb") as f:
        require(hashlib.file_digest(f,"sha256").hexdigest() == RUNS[run][1], "artifact hash")
    with tempfile.TemporaryDirectory() as d, zipfile.ZipFile(path) as z:
        root = Path(d).resolve()
        require(all((root / n).resolve().is_relative_to(root) for n in z.namelist()), "invalid path")
        require(sum(i.file_size for i in z.infolist()) < 100_000_000, "unexpected size")
        z.extractall(root)
        return analyze(root, run)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifacts", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = {r:archive(args.artifacts / ("multi-"+r+".zip"), r) for r in RUNS}
    ids = [s["runId"] for item in result.values() for s in item["stages"].values()]
    require(len(ids) == len(set(ids)) == 15, "duplicate or missing run")
    with args.output.open("x", encoding="utf8", newline="\n") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
