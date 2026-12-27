"""Prepare candidate E4 edits only. Do not generate proposals or execute a cluster."""
import argparse
import csv
import json
from copy import deepcopy
from pathlib import Path

from netpolguard.mutations.corpus import apply_mutation, digest, resource_key
from netpolguard.mutations.model import evaluate
from netpolguard.remediation.core import policy
from netpolguard.tam import validate_tam
from scripts.score_single_node import check, read
from scripts.single_node_scale import ROOT

APPS = ("teastore", "online-boutique", "train-ticket")
PILOT = ROOT.parent / "docs/experiments/rq2-pilot.csv"


def templates(obj):
    rules = obj["spec"]["ingress"]
    check(len(rules) == 1 and len(rules[0]["from"]) == 1, resource_key(obj))
    narrowed = deepcopy(rules)
    labels = narrowed[0]["from"][0]["podSelector"]["matchLabels"]
    check("npg-helper" not in labels and "npg-application" in labels, resource_key(obj))
    labels["npg-helper"] = "npg-witness"
    widened = deepcopy(rules)
    widened.append({"ports": deepcopy(rules[0]["ports"]), "from": [
        {"podSelector": {"matchLabels": {"npg-helper": "npg-" + name}}}
        for name in ("witness", "outsider")]})
    for name, after in (("conjoined-label", narrowed), ("shared-helper-rule", widened)):
        yield name, dict(resource=resource_key(obj), path=["spec", "ingress"], action="replace",
                         before=rules, after=after)


def positions(base, tam, excluded):
    eligible = []
    for obj in base:
        if resource_key(obj) in excluded:
            continue
        name = obj["metadata"]["name"].removeprefix("app-")
        relations = [r for r in tam["relations"] if r["destination"] == name]
        allowed = sorted(r["id"] for r in relations if r["expected"] == "allow")
        denied = sorted(r["id"] for r in relations if r["source"] == "npg-outsider"
                        and r["expected"] == "deny")
        if allowed and denied:
            eligible.append((len(allowed), name, obj, allowed, denied))
    eligible.sort(key=lambda item: item[:2])
    check(len(eligible) >= 5, "Insufficient destinations")
    return [eligible[(len(eligible)-1)*i//4] for i in range(5)]


def prepare(app, pilot):
    folder = ROOT / ("applications/train-ticket/generated" if app == "train-ticket"
                     else "extended-candidates-v2/" + app)
    files = {k: read(folder / (k + ".json")) for k in
             ("app", "tam", "controls", "control-policies", "baseline", "cases")}
    tam, base = files["tam"], files["baseline"]["items"]
    check(not validate_tam(tam), app)
    excluded = {c["mutation"]["resource"] for c in files["cases"]}
    pods = [{"kind": "Pod", "metadata": {**x["metadata"],
             "labels": x["spec"]["template"]["metadata"]["labels"]}}
            for x in files["app"]["items"] if x["kind"] == "Deployment"]
    common = pods + files["control-policies"]["items"]
    expected = {r["id"]: r["expected"] for r in tam["relations"]}
    check(evaluate(common + base, tam) == expected, app)
    cases = []
    for count, name, obj, allowed, denied in positions(base, tam, excluded):
        for template, mutation in templates(obj):
            updated = apply_mutation(base, mutation)
            edited = next(x for x in updated if resource_key(x) == mutation["resource"])
            policy(edited)
            modeled = evaluate(common + updated, tam)
            under = template == "conjoined-label"
            ids = allowed if under else denied
            predicted = dict(expected)
            predicted.update(dict.fromkeys(ids, "deny" if under else "allow"))
            check(modeled == predicted, (app, name, template))
            check(digest(updated) not in {c["afterSha256"] for c in files["cases"]}, name)
            cases.append(dict(id=f"{app}/{name}/{template}", destination=name,
                              seenInS2Pilot=obj["metadata"]["name"] in pilot,
                              allowedSourceRelations=count, mutation=mutation,
                              afterSha256=digest(updated), targetRelationId=ids[0],
                              preliminaryDrift=dict.fromkeys(ids, "under-permission" if under else "over-permission")))
    return dict(application=app, excludedResources=sorted(excluded),
                inputDigests={k: digest(v) for k, v in files.items()}, cases=cases)


def generate():
    with PILOT.open(encoding="utf8") as f:
        pilot = {row["target"] for row in csv.DictReader(f)}
    return dict(status="candidate-only", independentReview=False, runtimeExecuted=False,
                proposalsGenerated=False, applications=[prepare(app, pilot) for app in APPS])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = generate()
    with args.output.open("x", encoding="utf8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
        f.write("\n")
