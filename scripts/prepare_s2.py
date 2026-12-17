"""Freeze fresh paired S2 trials without contacting a cluster."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from netpolguard.mutations.corpus import apply_mutation, digest, resource_key
from netpolguard.oam import tam_digest
from netpolguard.probe_planner import build_plan
from scripts.audit_s2_pair import FULL, S2, RULE, CONFIG
from scripts.score_single_node import check, read
from scripts.single_node_scale import ROOT, load

SIZES = {"small": {"teastore": 2, "online-boutique": 1},
         "medium": {"teastore": 6, "online-boutique": 3}}


def save(path, data):
    with path.open("x", encoding="utf8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def schedule(profile, keys):
    rows = []
    with (ROOT.parent / "docs/experiments/ec2-180/pairs.csv").open(encoding="utf8") as f:
        for r in csv.DictReader(f):
            if r["profile"] != profile:
                continue
            first = r["first"]
            check(first in (FULL, S2), "Invalid strategy")
            rows.append({"round": int(r["round"]), "index": int(r["index"]),
                         "key": r["application"] + "/" + r["case"],
                         "order": [first, FULL if first == S2 else S2]})
    check(len(rows) == 90 and len(keys) == 18, "Incomplete schedule")
    for n in range(1, 6):
        group = [r for r in rows if r["round"] == n]
        check([r["index"] for r in group] == list(range(18))
              and {r["key"] for r in group} == set(keys)
              and Counter(r["order"][0] for r in group) == {FULL: 9, S2: 9}, n)
    return rows


TICKET = "train-ticket"
PROFILES = (*SIZES, "extended-small", "extended-medium", TICKET)


def ticket_schedule(keys):
    check(set(keys) == {TICKET + "/" + x for x in ("peer-mismatch", "extra-peer", "equivalent-peer")},
          "Unexpected Train Ticket pilot cases")
    return [dict(round=n, index=i, key=key, order=[FULL, S2] if (i + n) % 2 else [S2, FULL])
            for n in (1, 2) for i, key in enumerate(sorted(keys))]


def prepare(profile):
    if profile.startswith("extended-"):
        from scripts.s2_destinations import extended
        return extended(profile, prepare(profile.removeprefix("extended-")))
    before, inputs, cases = [], {}, {}
    ticket_cases = None
    sizes = {TICKET: 1} if profile == TICKET else SIZES[profile]
    for app, replicas in sizes.items():
        folder = (ROOT / "applications/train-ticket/generated" if app == TICKET
                  else ROOT / "extended-candidates-v2" / app)
        manifest, tam, controls = load(app, replicas)
        baseline = read(folder / "baseline.json")
        helper = read(folder / "control-policies.json")
        inputs[app] = {"app": manifest, "tam": tam, "controls": controls,
                       "baseline": baseline, "control-policies": helper}
        for doc in (manifest, baseline, helper):
            before.extend(doc["items"])
        corpus = read(folder / "cases.json")
        if profile == TICKET:
            ticket_cases = corpus
        for c in corpus:
            check(c["baselineSha256"] == digest(baseline["items"]) and
                  c["tamSha256"] == tam_digest(tam), c["id"])
            changed = apply_mutation(baseline["items"], c["mutation"])
            check(digest(changed) == c["afterSha256"], c["id"])
            key = app + "/" + c["id"]
            check(key not in cases, key)
            cases[key] = {"app": app, "resource": c["mutation"]["resource"], "changed": changed}
    rows = ticket_schedule(cases) if profile == TICKET else schedule(profile, cases)
    plan = finalize(profile, before, inputs, cases, rows)
    if ticket_cases is not None:
        plan["caseDigest"] = digest(ticket_cases)
    return plan


def finalize(profile, before, inputs, cases, rows):
    deployments = {(x["metadata"]["namespace"], x["metadata"]["name"]): x["spec"].get("replicas", 1)
                   for x in before if x["kind"] == "Deployment"}
    for case in cases.values():
        baseline = inputs[case["app"]]["baseline"]["items"]
        after = [x for x in before if x not in baseline] + case.pop("changed")
        old, new = [{resource_key(x): x for x in snap} for snap in (before, after)]
        check(len(old) == len(before) and len(new) == len(after)
              and {k for k in old.keys() | new.keys() if old.get(k) != new.get(k)} == {case["resource"]}
              and old[case["resource"]]["kind"] == "NetworkPolicy", case["resource"])
        case.update(after=after, selected={}, fallback={}, plannedAttempts={FULL: 0, S2: 0})
        for app, data in inputs.items():
            tam = data["tam"]
            plan = build_plan(tam, S2, before, after, tam, selection_rule=RULE)
            ids = sorted(r["relationId"] for r in plan["selectedRelations"])
            case["selected"][app] = ids
            if plan["fallbackReason"]:
                case["fallback"][app] = plan["fallbackReason"]
            counts = {w["id"]: deployments[w["namespace"], w["name"]] for w in tam["workloads"]}
            for r in tam["relations"]:
                cost = counts[r["source"]] * counts[r["destination"]]
                case["plannedAttempts"][FULL] += cost
                if r["id"] in ids:
                    case["plannedAttempts"][S2] += cost
    return {"profile": profile, "selectionRule": RULE, "config": CONFIG, "runtimeExecuted": False,
            "before": before, "inputs": inputs, "cases": cases, "schedule": rows}


def export(plan, dest):
    dest.mkdir(parents=True, exist_ok=False)
    for app, data in plan["inputs"].items():
        folder = dest / "inputs" / app
        folder.mkdir(parents=True)
        for key, value in data.items():
            save(folder / (key + ".json"), value)
    save(dest / "before.json", plan["before"])
    summary = {k: v for k, v in plan.items() if k not in ("inputs", "before", "cases")}
    summary["inputDigest"] = digest(plan["inputs"])
    summary["cases"] = {}
    for key, case in plan["cases"].items():
        summary["cases"][key] = {k: v for k, v in case.items() if k != "after"}
        summary["cases"][key]["afterDigest"] = digest(case["after"])
    save(dest / "schedule.json", summary)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=PROFILES)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    export(prepare(args.profile), args.destination)
