"""Validate actual pod populations at the pre-probe inventory of each scored block."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from scripts.score_single_node import read, check
from scripts.audit_scale_method import verify_block

SUPPORT = {"npg-outsider", "npg-sentinel", "npg-witness"}


def population(items, ns, desired):
    resources = [x for x in items if x["metadata"].get("namespace") == ns]
    deployments = {x["metadata"]["name"]: x for x in resources if x["kind"] == "Deployment"}
    check(set(deployments) == set(desired) | SUPPORT, ns)
    counts = Counter()
    images = defaultdict(set)
    for obj in resources:
        if obj["kind"] != "Pod":
            continue
        meta, status = obj["metadata"], obj["status"]
        owner, = [o for o in meta["ownerReferences"] if o.get("controller")]
        check(owner["kind"] == "ReplicaSet", meta["name"])
        name = owner["name"].rsplit("-", 1)[0]
        check(not meta.get("deletionTimestamp") and status["phase"] == "Running"
              and any(c["type"] == "Ready" and c["status"] == "True" for c in status["conditions"]), meta["name"])
        counts[name] += 1
        containers = status["containerStatuses"]
        check(len(containers) == len(obj["spec"]["containers"]) > 0, name)
        for c in containers:
            check(c["ready"] and "sha256:" in c["imageID"], name)
            images[name, c["name"]].add(c["imageID"])
    check(counts == {**desired, **dict.fromkeys(SUPPORT, 1)}, (ns, counts))
    for name, n in counts.items():
        dep = deployments[name]
        check(dep["spec"].get("replicas", 1) == dep["status"]["readyReplicas"] == n, name)
    check(all(len(v) == 1 for v in images.values()), "Different images within a deployment")
    return {"applicationPods": sum(desired.values()), "supportPods": len(SUPPORT),
            "replicas": dict(counts), "images": {"/".join(k): next(iter(v)) for k,v in images.items()}}


def inventory(d):
    verify_block(d)
    out = d / "out"
    node, = read(out / "nodes.json")["items"]
    cilium, = [c for c in read(out / "helm.json") if c["name"] == "cilium"]
    check(cilium["status"] == "deployed", d)
    items = read(out / "inventory.json")["items"]
    pod_ns = Counter(x["metadata"]["namespace"] for x in items if x["kind"] == "Pod")
    result = {"kubernetes": read(out / "versions.json")["serverVersion"]["gitVersion"],
              "cilium": cilium["app_version"], "capacity": node["status"]["capacity"],
              "podsByNamespace": dict(pod_ns), "preProbePods": sum(pod_ns.values())}
    for app in ("teastore", "online-boutique"):
        desired = {x["metadata"]["name"]: x["spec"].get("replicas", 1)
                   for x in read(out / (app+"-app.json"))["items"] if x["kind"] == "Deployment"}
        result[app] = population(items, "kltn-s4-"+app, desired)
    return result


def audit(folder):
    profiles = {}
    summary = read(folder / "summary.json")
    for block in summary["blocks"]:
        name = block["directory"]
        data = inventory(folder.parent / name)
        memory = data["capacity"].pop("memory")
        group = profiles.setdefault(block["profile"], {"blocks": [], "inventory": data, "nodeMemory": {}})
        group["nodeMemory"][name] = memory
        check(group["inventory"] == data, f"Inventory changed in {name}")
        group["blocks"].append(name)
    return profiles


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("snapshot", type=Path)
    folder = parser.parse_args().snapshot
    result = audit(folder)
    with (folder/"inventory-audit.json").open("x") as f:
        json.dump(result, f, indent=2)
    for k,v in result.items():
        print(k, len(v["blocks"]), v["inventory"]["podsByNamespace"])
