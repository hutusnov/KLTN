"""Reconcile isolated scenario sizes with replica counts before dispatch."""
from pathlib import Path
import sys

from netpolguard.scope import resolve
from scripts.extended_kind_schedule import load
from scripts.prepare_s2 import check, prepare, save
from scripts.tea_recommender_trial import inputs


def sizes(data):
    scope = resolve(data["tam"], data["controls"], data["before"]["items"])
    check(scope == resolve(data["tam"], data["controls"], data["after"]["items"]), "Replica scope changed")
    selected = data["plan"]["selected"]
    check(len(set(selected)) == len(selected), "Duplicate selection")
    return scope["fullPairs"], sum(scope["relationPairs"][rid] for rid in selected)


def forecast():
    plan = prepare("extended-small")
    rows = [r for r in load("extended-kind-schedule.csv") if r["phase"] == "new-target"]
    pilot = {(r["target"], r["mutation"]): r for r in load("rq2-pilot.csv") if r["profile"] == "small"}
    results = []
    tested = set()
    for row in rows:
        key = row["case"]
        app, target, mutation = key.split("/")
        data = inputs(case=key, prepared=plan)
        full, subset = sizes(data)
        earlier = pilot[target, mutation]
        check([full, subset] == [int(earlier[k]) for k in ("namespace", "relation")], key)
        planned = {app + "/" + r for r in data["plan"]["selected"]}
        check(sorted(planned) == row["planned"].split() and not planned & tested, key)
        tested.update(planned)
        drift = {app + "/" + r: v for r, v in data["static_labels"].items() if v != "match"}
        check(sorted(drift) == row["predicted"].split() and drift.keys() <= planned, key)
        results.append(dict(case=key, fullPairs=full, selectedPairs=subset,
                            planned=sorted(planned), predicted=drift))
    check(tested == {r["relation"] for r in load("s2-extended-evidence.csv")
                     if r["kindMissingRule"] == "outside-two-trials"}, "Coverage mismatch")
    return dict(runtimeExecuted=False, uniqueRelations=len(tested), trials=results,
                fullPairs=sum(r["fullPairs"] for r in results),
                selectedPairs=sum(r["selectedPairs"] for r in results))


if __name__ == "__main__":
    save(Path(sys.argv[1]), forecast())
