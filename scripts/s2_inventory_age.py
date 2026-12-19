"""Retrospective scope coverage using only pre-change labels for planning."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from netpolguard.probe_planner.relation_pilot import plan_relations
from scripts.prepare_s2 import read, check

DOCS = Path(__file__).resolve().parents[1] / "docs/experiments"


def plans(tam, before, after, opened, baseline):
    result = {}
    for name, pods in (("template", None), ("open", opened), ("baseline", baseline)):
        if name != "template":
            check(pods and set(pods) == {w["id"] for w in tam["workloads"]}, "Incomplete inventory")
        plan = plan_relations(tam, before, after, tam, inventory=pods)
        result[name] = dict(selected=plan["selected"], fallback=plan["fallbackReason"])
    return result


def label_changes(a, b):
    def index(inv):
        return {(wid, p["uid"]): p["labels"] for wid, pods in inv.items() for p in pods}

    old, new = index(a), index(b)
    check(old.keys() == new.keys(), "Pod replacement or workload reassignment")
    return sorted((wid, key, old[wid, uid].get(key), new[wid, uid].get(key))
                  for wid, uid in old for key in old[wid, uid].keys() | new[wid, uid].keys()
                  if old[wid, uid].get(key) != new[wid, uid].get(key))


def analyze(directory):
    entries = read(DOCS / "synthetic-study-manifest.json")
    labels = read(DOCS / "s2-label-runtime.json")
    for layout, row in labels.items():
        entries.append(dict(layout=layout, case="injected-label", sha256=row["sha256"],
                            commit=row["commit"], archive=f"NetPolGuard-label-{layout}-50439178083-1.zip"))
    check(len(set((e["layout"], e["case"]) for e in entries)) == len(entries) == 22, "Missing cases")
    for entry in entries:
        path = directory / entry["archive"]
        check(path.resolve().parent == directory.resolve() and sha256(path.read_bytes()).hexdigest()
              == entry["sha256"], entry["archive"])
        with ZipFile(path) as z:
            def load(name):
                return json.loads(z.read("trial/" + name + ".json"))

            def inventory(stage):
                data = load(stage + "/synthetic/evidence")
                check(data["status"] == "complete" and data["inventoryStable"], stage)
                return data["originalInventory"]

            check(load("run")["commit"] == entry["commit"], "Revision mismatch")
            a, b = inventory("open"), inventory("baseline")
            result = plans(load("tam"), load("before")["items"], load("after")["items"], a, b)
            check(result["template"]["selected"] == load("plan")["selected"], "Changed template plan")
            reference = load("reference/synthetic/report")["relations"]
            check(len({r["relationId"] for r in reference}) == len(reference) == 9 and
                  all(r["classification"] in ("over-permission", "under-permission", "match")
                      for r in reference), "Incomplete full matrix")
            drift = {r["relationId"]: r["classification"] for r in reference if r["classification"] != "match"}
            check(drift == load("comparison")["referenceDrift"], "Reference differs")
            for plan in result.values():
                plan["outside"] = sorted(drift.keys() - set(plan["selected"]))
            yield dict(layout=entry["layout"], scenario=entry["case"], scope=result, reference=drift,
                       labelChanges=label_changes(a, b), sameUids=True)


if __name__ == "__main__":
    rows = list(analyze(Path(sys.argv[1])))
    with Path(sys.argv[2]).open("x", encoding="utf8", newline="\n") as out:
        for row in rows:
            print(json.dumps(row, sort_keys=True), file=out)
