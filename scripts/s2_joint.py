"""Exercise simultaneous, namespace-disjoint changes using the real S2 planner."""
import csv
import sys
from itertools import product

from netpolguard.mutations.model import evaluate
from scripts.prepare_s2 import ROOT, RULE, S2, build_plan, check, prepare, read, resource_key


def combine(before, changes):
    result = {resource_key(x): x for x in before}
    seen = set()
    for case in changes:
        key = case["resource"]
        check(key in result and key not in seen, key)
        seen.add(key)
        replacement = {resource_key(x): x for x in case["after"]}
        old = result.pop(key)
        if key in replacement:
            check(old != replacement[key], key)
            result[key] = replacement[key]
    return list(result.values())


def model(snapshot, tam):
    docs = [x for x in snapshot if x["kind"] in ("Namespace", "NetworkPolicy")]
    docs.extend({"kind": "Pod", "metadata": {**d["metadata"],
                 "labels": d["spec"]["template"]["metadata"]["labels"]}}
                for d in snapshot if d["kind"] == "Deployment")
    result = evaluate(docs, tam)
    return {r["id"]: ("match" if result[r["id"]] == r["expected"] else
                      "under-permission" if r["expected"] == "allow" else "over-permission")
            for r in tam["relations"]}


def audit(profile):
    p = prepare(profile)
    apps = ("teastore", "online-boutique")
    labels = {app + "/" + c["id"]: c["expected"]["labels"]
              for app in apps for c in read(ROOT / "extended-candidates-v2" / app / "cases.json")}
    check(labels.keys() == p["cases"].keys(), "Case mismatch")
    groups = [[k for k, v in p["cases"].items() if v["app"] == app] for app in apps]
    for app in apps:
        check(set(model(p["before"], p["inputs"][app]["tam"]).values()) == {"match"}, app)
    for keys in product(*groups):
        cases = [p["cases"][k] for k in keys]
        after = combine(p["before"], cases)
        for app, key, case in zip(apps, keys, cases):
            tam = p["inputs"][app]["tam"]
            check(model(after, tam) == labels[key], keys)
            affected = {k for k, v in labels[key].items() if v != "match"}
            plan = build_plan(tam, S2, p["before"], after, tam, selection_rule=RULE)
            ids = {r["relationId"] for r in plan["selectedRelations"]}
            single = set(case["selected"][app])
            yield (*keys, app, len(affected), len(ids), ",".join(sorted(ids)),
                   ",".join(sorted(affected - ids)), ",".join(sorted(single ^ ids)),
                   plan["fallbackReason"] or "")


if __name__ == "__main__":
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow("tea boutique app expected count selected missed symmetricDifference fallback".split())
    out.writerows(audit(sys.argv[1]))
