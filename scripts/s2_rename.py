"""Offline identity invariance on the Deployment/NetworkPolicy projection of EC2 cases."""
import json
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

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


def shift_port(value):
    check(type(value) is int and 1 <= value <= 65535, "Expected numeric port")
    return 1 + (value - 1 + 32768) % 65535


def shift_inputs(tam, *snapshots):
    # Shared mapping objects must be shifted once per serialized occurrence.
    tam, *snapshots = json.loads(json.dumps([tam, *snapshots]))
    for relation in tam["relations"]:
        relation["port"] = shift_port(relation["port"])
    validate_tam(tam)
    for snapshot in snapshots:
        for resource in snapshot:
            if resource["kind"] == "NetworkPolicy":
                for direction in ("ingress", "egress"):
                    for rule in resource["spec"].get(direction, []):
                        for entry in rule.get("ports", []):
                            check("endPort" not in entry, "Port ranges cannot be shifted")
                            if "port" in entry:
                                entry["port"] = shift_port(entry["port"])
    return tam, *snapshots


def compare(case, app, tam, before, *, ports=False):
    results = []
    variants = [(False, False), (True, False)]
    if ports:
        variants.extend([(False, True), (True, True)])
    for renamed, shifted in variants:
        t = rename_tam(tam) if renamed else tam
        ids = {alias("edge", r["id"]) if renamed else r["id"]: r["id"] for r in tam["relations"]}
        check(len(ids) == len(tam["relations"]), "Identifier collision")
        old, new = projection(before, renamed), projection(case["after"], renamed)
        if shifted:
            t, old, new = shift_inputs(t, old, new)
        plan = build_plan(t, S2, old, new, t, selection_rule=RULE)
        selected = sorted(ids[r["relationId"]] for r in plan["selectedRelations"])
        check(selected == case["selected"][app] and not plan["fallbackReason"], "Selection changed")
        results.append([{ids[k]: v for k, v in model(snapshot, t).items()} for snapshot in (old, new)])
    check(all(result == results[0] for result in results[1:]), "Modeled connectivity changed")
    baseline, changed = results[0]
    check(baseline == {r["id"]: r["expected"] for r in tam["relations"]}, "Baseline mismatch")
    return dict(selected=selected, changed=sorted(k for k in baseline if baseline[k] != changed[k]))


def run(profile, *, ports=False):
    p = prepare(profile)
    cases = {key: {app: compare(case, app, data["tam"], p["before"], ports=ports) for app, data in p["inputs"].items()}
             for key, case in p["cases"].items()}
    check(len(cases) == 18, "Incomplete case set")
    return cases


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--ports", action="store_true")
    args = parser.parse_args()
    small, medium = (run(profile, ports=args.ports) for profile in ("small", "medium"))
    check(small == medium, "Scale changed results")
    report = dict(runtimeExecuted=False, profiles=["small", "medium"], cases=small)
    if args.ports:
        report.update(portOffset=32768, modulus=65535, variants=["original", "names", "ports", "both"])
    save(args.output, report)
