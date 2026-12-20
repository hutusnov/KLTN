"""Offline identity invariance on the Deployment/NetworkPolicy projection of EC2 cases."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import sys

from scripts.prepare_s2 import prepare, check, build_plan, S2, RULE, save
from scripts.rq2_synthetic import model
from netpolguard.tam import validate_tam


def alias(kind, value):
    return kind + "-" + sha256(value.encode()).hexdigest()[:16]


def labels(mapping):
    return {alias("key", k): alias("value", v) for k, v in mapping.items()}


def rename_tam(original):
    tam = deepcopy(original)
    tam["metadata"]["name"] = alias("app", tam["metadata"]["name"])
    for w in tam["workloads"]:
        w.update(id=alias("unit", w["id"]), namespace=alias("ns", w["namespace"]),
                 name=alias("obj", w["name"]), matchLabels=labels(w["matchLabels"]))
    for r in tam["relations"]:
        r.update(id=alias("edge", r["id"]), source=alias("unit", r["source"]),
                 destination=alias("unit", r["destination"]))
    tam["relations"].reverse()
    tam["workloads"].reverse()
    validate_tam(tam)
    return tam


def remap(obj):
    if isinstance(obj, list):
        return [remap(v) for v in obj]
    if not isinstance(obj, dict):
        return obj
    check(not ({"matchExpressions", "namespaceSelector"} & obj.keys()), "Unsupported selector")
    return {k: labels(v) if k in ("matchLabels", "labels") else remap(v) for k, v in obj.items()}


def projection(snapshot, rename):
    docs = []
    for obj in snapshot:
        if obj["kind"] not in ("Deployment", "NetworkPolicy"):
            continue
        meta = obj["metadata"]
        spec = obj["spec"]
        if obj["kind"] == "Deployment":
            spec = dict(selector=spec["selector"], replicas=spec.get("replicas", 1),
                        template=dict(metadata=dict(labels=spec["template"]["metadata"]["labels"])))
        name, ns = meta["name"], meta["namespace"]
        if rename:
            name, ns, spec = alias("obj", name), alias("ns", ns), remap(spec)
        docs.append(dict(apiVersion=obj["apiVersion"], kind=obj["kind"],
                         metadata=dict(name=name, namespace=ns), spec=spec))
    return docs[::-1] if rename else docs


def compare(case, app, tam, before):
    results = []
    for renamed in (False, True):
        t = rename_tam(tam) if renamed else tam
        ids = {alias("edge", r["id"]) if renamed else r["id"]: r["id"] for r in tam["relations"]}
        check(len(ids) == len(tam["relations"]), "Identifier collision")
        old, new = projection(before, renamed), projection(case["after"], renamed)
        plan = build_plan(t, S2, old, new, t, selection_rule=RULE)
        selected = sorted(ids[r["relationId"]] for r in plan["selectedRelations"])
        check(selected == case["selected"][app] and not plan["fallbackReason"], "Selection changed")
        results.append([{ids[k]: v for k, v in model(snapshot, t).items()} for snapshot in (old, new)])
    check(results[0] == results[1], "Modeled connectivity changed")
    baseline, changed = results[0]
    check(baseline == {r["id"]: r["expected"] for r in tam["relations"]}, "Baseline mismatch")
    return dict(selected=selected, changed=sorted(k for k in baseline if baseline[k] != changed[k]))


def run(profile):
    p = prepare(profile)
    cases = {key: {app: compare(case, app, data["tam"], p["before"]) for app, data in p["inputs"].items()}
             for key, case in p["cases"].items()}
    check(len(cases) == 18, "Incomplete case set")
    return cases


if __name__ == "__main__":
    small, medium = map(run, ("small", "medium"))
    check(small == medium, "Scale changed results")
    save(Path(sys.argv[1]), dict(runtimeExecuted=False, profiles=["small", "medium"], cases=small))
