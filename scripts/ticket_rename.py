"""Replay S2 identity changes on measured Train Ticket inventories and the full static TAM."""
from pathlib import Path
import sys

from netpolguard.probe_planner.relation_pilot import plan_relations
from scripts.s2_rename import alias, labels, projection, rename_tam, model
from scripts.ticket_runtime_coverage import SOURCE, DOCS, inputs, trials, read, save, check, replay


def inventory_alias(inventory):
    return {alias("unit", key): [dict(namespace=alias("ns", p["namespace"]), labels=labels(p["labels"]))
                                 for p in reversed(pods)] for key, pods in inventory.items()}


def verify(tam, before, after, inventory=None):
    baseline = {r["id"]: r["expected"] for r in tam["relations"]}
    results = []
    for rename in (False, True):
        current = rename_tam(tam) if rename else tam
        inv = inventory_alias(inventory) if rename and inventory is not None else inventory
        ids = {alias("edge", k) if rename else k: k for k in baseline}
        old, new = [projection(items, rename) for items in (before, after)]
        plan = plan_relations(current, old, new, current, inventory=inv)
        check(not plan["fallbackReason"], "Unexpected fallback")
        initial, changed = [{ids[k]: v for k, v in model(x, current).items()} for x in (old, new)]
        check(initial == baseline and changed.keys() == baseline.keys(), "Unexpected baseline or scope")
        results.append(dict(selected=sorted(ids[k] for k in plan["selected"]),
                            drift={k: "under-permission" if baseline[k] == "allow" else "over-permission"
                                   for k in sorted(baseline) if changed[k] != baseline[k]}))
    check(results[0] == results[1], "Renaming changed results")
    return results[0]


def run(parent):
    archived = replay(parent)
    check(archived == read(DOCS / "ticket-coverage.json"), "Archive mismatch")
    full = read(SOURCE / "tam.json")
    base = [o for name in ("app", "control-policies", "baseline")
            for o in read(SOURCE / (name + ".json"))["items"]]
    cases = {}
    for row, (_, case, _, folder) in zip(archived["trials"], trials(), strict=True):
        f = inputs(case)
        old, new = [f[k]["items"] for k in ("before", "after")]
        evidence = read(parent / folder / "trial/selected/synthetic/evidence.json")
        found = verify(f["tam"], old, new, evidence["originalInventory"])
        check(found["selected"] == sorted(evidence["selection"]["relationIds"]) == sorted(row["selected"])
              and found["drift"] == row["drift"], "Measured scope differs")
        (a, b), = [(x, y) for x, y in zip(old, new, strict=True) if x != y]
        check(base.count(a) == 1 and a["kind"] == "NetworkPolicy", "Unexpected edit")
        projected = verify(full, base, [b if o == a else o for o in base])
        scope = set(row["full"])
        check(scope.intersection(projected["selected"]) == set(found["selected"])
              and {k: v for k, v in projected["drift"].items() if k in scope} == found["drift"],
              "Full projection differs inside slice")
        result = dict(sliceReplay=found, fullStatic=projected)
        check(cases.setdefault(case, result) == result, "Different outcomes across orders")
    return dict(renamedRuntimeExecuted=False, measuredInventories=len(archived["trials"]),
                staticRelations=len(full["relations"]), cases=cases)


if __name__ == "__main__":
    parent, output = map(Path, sys.argv[1:])
    save(output, run(parent))
