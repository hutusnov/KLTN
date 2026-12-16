"""Static-only sensitivity study for fixed Deployment labels. No cluster access."""
import argparse
import csv
from copy import deepcopy
from pathlib import Path

from netpolguard.mutations.corpus import digest
from netpolguard.mutations.model import evaluate
from netpolguard.probe_planner import build_plan
from netpolguard.probe_planner.relation_pilot import plan_relations
from scripts.score_single_node import check, read
from scripts.single_node_scale import ROOT, load

APPS = ("teastore", "online-boutique")
EXCLUDE = {"app-teastore-auth", "app-adservice"}


def edits(policies):
    for i, policy in enumerate(policies):
        name = policy["metadata"]["name"]
        if name in EXCLUDE:
            continue
        for mode in ("missing-rule", "extra-peer", "duplicate-peer"):
            new = deepcopy(policies)
            rules = new[i]["spec"]["ingress"]
            check(len(rules) == 1, name)
            peers = rules[0]["from"]
            if mode == "missing-rule":
                rules.clear()
            elif mode == "extra-peer":
                peers.append({"podSelector": {"matchLabels": {"npg-helper": "npg-outsider"}}})
            else:
                peers.append(deepcopy(peers[0]))
            yield name, mode, new


def generate(profile):
    apps = ("train-ticket",) if profile == "train-ticket" else APPS
    sizes = {"small": (2, 1), "medium": (6, 3), "train-ticket": (1,)}[profile]
    common, pods, policies, tams, counts = [], [], [], {}, {}
    for app, size in zip(apps, sizes, strict=True):
        manifest, tams[app], _ = load(app, size)
        folder = (ROOT / "applications/train-ticket/generated" if app == "train-ticket"
                  else ROOT / "extended-candidates-v2" / app)
        common.extend(manifest["items"])
        common.extend(read(folder / "control-policies.json")["items"])
        policies.extend(read(folder / "baseline.json")["items"])
        for obj in manifest["items"]:
            if obj["kind"] == "Deployment":
                meta = obj["metadata"]
                labels = obj["spec"]["template"]["metadata"]["labels"]
                pods.append({"kind": "Pod", "metadata": {**meta, "labels": labels}})
                counts[meta["namespace"], meta["name"]] = obj["spec"].get("replicas", 1)
    reference = pods + [o for o in common if o["kind"] == "NetworkPolicy"]
    for app, tam in tams.items():
        baseline = {r["id"]: r["expected"] for r in tam["relations"]}
        check(evaluate(reference + policies, tam) == baseline, app)

    for target, mode, changed in edits(policies):
        chosen, drift = set(), set()
        attempts = [0, 0, 0]
        for app, tam in tams.items():
            s1 = build_plan(tam, "change-aware", common+policies, common+changed, tam)
            s2 = plan_relations(tam, common+policies, common+changed, tam)
            check(not s2["fallbackReason"], target)
            ids = {x["relationId"] for x in s1["selectedRelations"]}
            replicas = {w["id"]: counts[w["namespace"], w["name"]] for w in tam["workloads"]}
            modeled = evaluate(reference+changed, tam)
            for r in tam["relations"]:
                k = r["id"]
                key = app + "/" + k
                if modeled[k] != r["expected"]:
                    drift.add(key)
                if k in s2["selected"]:
                    chosen.add(key)
                cost = replicas[r["source"]] * replicas[r["destination"]]
                for j, keep in enumerate((True, k in ids, k in s2["selected"])):
                    attempts[j] += cost * int(keep)
        yield dict(profile=profile, target=target, mutation=mode, afterSha256=digest(changed),
                   full=attempts[0], namespace=attempts[1], relation=attempts[2],
                   selected=" ".join(sorted(chosen)), modeledDrift=" ".join(sorted(drift)),
                   omitted=" ".join(sorted(drift-chosen)), runtimeExecuted=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--train-ticket", action="store_true")
    args = parser.parse_args()
    profiles = ("train-ticket",) if args.train_ticket else ("small", "medium")
    rows = [row for p in profiles for row in generate(p)]
    with args.output.open("x", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
