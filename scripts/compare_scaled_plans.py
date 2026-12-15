"""Offline selection only, for the pinned ingress-only mutation fixtures."""

import json
import sys
from pathlib import Path

from netpolguard.mutations.corpus import apply_mutation, digest, resource_key
from netpolguard.probe_planner import build_plan
from scripts.score_single_node import check, read
from scripts.single_node_scale import ROOT, load


def direct(tam, deployments, old, new):
    """Union of the before/after destination selectors. Unsupported input selects all."""
    targets = set()
    policies = [p for p in (old, new) if p is not None]
    everything = {r["id"] for r in tam["relations"]}
    if not policies:
        return everything, True
    for policy in policies:
        spec = policy["spec"]
        selector = spec.get("podSelector")
        if (
            policy["kind"] != "NetworkPolicy"
            or spec.get("policyTypes") != ["Ingress"]
            or not isinstance(selector, dict)
            or set(selector) - {"matchLabels"}
        ):
            return everything, True
        ns = policy["metadata"]["namespace"]
        for w in tam["workloads"]:
            if w["namespace"] != ns:
                continue
            obj = deployments.get((ns, w["name"]))
            if obj is None:
                return everything, True
            labels = obj["spec"]["template"]["metadata"]["labels"]
            if all(
                labels.get(k) == v for k, v in selector.get("matchLabels", {}).items()
            ):
                targets.add(w["id"])
    return {r["id"] for r in tam["relations"] if r["destination"] in targets}, False


def compare(profile):
    apps = ("teastore", "online-boutique")
    sizes = {"small": (2, 1), "medium": (6, 3)}[profile]
    bundles = {a: load(a, n) for a, n in zip(apps, sizes, strict=True)}
    folders = {a: ROOT / "extended-candidates-v2" / a for a in apps}
    common = [
        o
        for a in apps
        for doc in (bundles[a][0], read(folders[a] / "control-policies.json"))
        for o in doc["items"]
    ]
    deployments = {
        (o["metadata"]["namespace"], o["metadata"]["name"]): o
        for o in common
        if o["kind"] == "Deployment"
    }
    policies = [o for a in apps for o in read(folders[a] / "baseline.json")["items"]]
    result = []
    for a in apps:
        for case in read(folders[a] / "cases.json"):
            patch = case["mutation"]
            before = read(folders[a] / "baseline.json")["items"]
            changed = apply_mutation(before, patch)
            check(digest(changed) == case["afterSha256"], case["id"])
            updated = apply_mutation(policies, patch)
            old, new = (
                next((o for o in group if resource_key(o) == patch["resource"]), None)
                for group in (policies, updated)
            )
            row = {
                "application": a,
                "case": case["id"],
                "profile": profile,
                "runtimeExecuted": False,
                "methods": {},
            }
            for app in apps:
                tam = bundles[app][1]
                replicas = {
                    w["id"]: deployments[(w["namespace"], w["name"])]["spec"].get(
                        "replicas", 1
                    )
                    for w in tam["workloads"]
                }
                plan = build_plan(
                    tam, "change-aware", common + policies, common + updated, tam
                )
                ids, fallback = direct(tam, deployments, old, new)
                for method, selected, reason in [
                    ("full", {r["id"] for r in tam["relations"]}, False),
                    (
                        "namespace",
                        {r["relationId"] for r in plan["selectedRelations"]},
                        bool(plan["fallbackReason"]),
                    ),
                    ("direct", ids, fallback),
                ]:
                    item = row["methods"].setdefault(
                        method, {"attempts": 0, "omittedPositive": [], "apps": {}}
                    )
                    item["apps"][app] = {
                        "relations": sorted(selected),
                        "fallback": reason,
                    }
                    item["attempts"] += sum(
                        replicas[r["source"]] * replicas[r["destination"]]
                        for r in tam["relations"]
                        if r["id"] in selected
                    )
                    if app == a:
                        item["omittedPositive"] = [
                            k
                            for k, v in case["expected"]["labels"].items()
                            if v != "match" and k not in selected
                        ]
            result.append(row)
    return result


if __name__ == "__main__":
    data = compare("small") + compare("medium")
    with Path(sys.argv[1]).open("x") as f:
        json.dump(data, f, indent=2)
    for p in ("small", "medium"):
        for m in ("full", "namespace", "direct"):
            rows = [r["methods"][m] for r in data if r["profile"] == p]
            print(
                p,
                m,
                len(rows),
                sum(x["attempts"] for x in rows),
                sum(len(x["omittedPositive"]) for x in rows),
            )
