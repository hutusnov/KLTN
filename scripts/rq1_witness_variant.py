"""Offline comparison only. Attach the existing witness rule to each application ingress policy."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import sys

from scripts.rq1_witness_sensitivity import DOCS, analyzer, check, classify, omit, prepare, read, save
from netpolguard.probe_planner.relation_pilot import plan_relations


def attach(items, namespace, names):
    local = [x for x in items if x["kind"] == "NetworkPolicy" and x["metadata"]["namespace"] == namespace]
    witness, = [x for x in local if x["metadata"]["name"] == "npg-witness-access"]
    rule, = witness["spec"]["ingress"]
    check(rule == {"from": [{"podSelector": {"matchLabels": {"npg-helper": "npg-witness"}}}]},
          "Unexpected witness grant")
    result = deepcopy(omit(items, namespace))
    for obj in result:
        if (obj["kind"] == "NetworkPolicy" and obj["metadata"]["namespace"] == namespace
                and obj["metadata"]["name"] in names):
            check(obj["spec"]["policyTypes"] == ["Ingress"], "Unexpected direction")
            obj["spec"]["ingress"].append(deepcopy(rule))
    return result


def diagnostics(tam):
    check(all("npg-witness" not in (r["source"], r["destination"]) for r in tam["relations"]),
          "Witness already in TAM")
    targets = sorted({(r["destination"], r["protocol"], r["port"]) for r in tam["relations"]})
    return dict(tam, relations=[dict(id=f"probe-{i}", source="npg-witness", destination=d,
                                     protocol=proto, port=port, expected="allow")
                                for i, (d, proto, port) in enumerate(targets)])


def run(binary, dest):
    original = read(DOCS / "rq1-witness-sensitivity.json")
    check(sha256(binary.read_bytes()).hexdigest() == original["binarySha256"], "Analyzer mismatch")
    dest.mkdir()
    p = prepare("small")
    rows = {}
    for app, data in p["inputs"].items():
        tam = data["tam"]
        extra = diagnostics(tam)
        ns, = {w["namespace"] for w in tam["workloads"]}
        names = {x["metadata"]["name"] for x in data["baseline"]["items"]}
        analyze = analyzer(binary, dest, app, [], {"tam": tam, "extra": extra})
        old = attach(p["before"], ns, names)
        for key, case in [("baseline", None), *p["cases"].items()]:
            if case and case["app"] != app:
                continue
            items = case["after"] if case else p["before"]
            new = attach(items, ns, names)
            plain = omit(items, ns)
            expected = original["cases"][key]["withoutWitness"] if case else {}
            check(classify(plain, tam) == classify(new, tam) == expected, "TAM changed")
            check(not classify(new, extra), "Listener unreachable")
            out = analyze(app + "-" + key.split("/")[-1], new)
            check(not out["extra"] and out["tam"] == {app + "/" + k: v for k, v in expected.items()},
                  "Analyzer disagreement")
            if case:
                plan = plan_relations(tam, old, new, tam)
                check(not plan["fallbackReason"] and plan["selected"] == case["selected"][app]
                      and set(expected) <= set(plan["selected"]), "Selection changed")
                rows[key] = dict(drift=expected, selected=plan["selected"],
                                 listenerTargets=len(extra["relations"]),
                                 blockedWithoutWitness=sorted(classify(plain, extra)),
                                 blockedWithAttachedRule=[])
    check(len(rows) == 18, "Missing cases")
    return dict(runtimeExecuted=False, profile="small", binarySha256=original["binarySha256"],
                excludedFromNPGuard=["teastore/r008"], cases=rows)


if __name__ == "__main__":
    binary, dest = map(Path, sys.argv[1:])
    save(dest / "result.json", run(binary.resolve(), dest))
