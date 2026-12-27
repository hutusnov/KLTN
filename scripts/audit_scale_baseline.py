"""Inspect each available baseline on disk without projecting later runs."""

import json
import sys
from pathlib import Path

from scripts.score_single_node import check, measure, read
from scripts.single_node_scale import load


def audit(d):
    root = d / "out"
    profile = read(root / "profile.json")["profile"]
    config = {"small": (2, 1), "medium": (6, 3)}[profile]
    fixtures = {}
    counts = {}
    apps = {}
    inventory = read(root / "inventory.json")["items"]
    nodes = read(root / "nodes.json")["items"]
    check(len(nodes) == 1, "Not a single node")
    for app, n in zip(("teastore", "online-boutique"), config, strict=True):
        manifest, tam, _ = load(app, n)
        check(read(root / (app + "-app.json")) == manifest, app)
        fixtures[app] = (tam, {})
        counts[app] = {
            o["metadata"]["name"]: o["spec"].get("replicas", 1)
            for o in manifest["items"]
            if o["kind"] == "Deployment"
        }
        selected = [
            o
            for o in inventory
            if o["kind"] == "Deployment"
            and o["metadata"]["namespace"] == "kltn-s4-" + app
        ]
        ready = {
            o["metadata"]["name"]: o["status"].get("readyReplicas", 0) for o in selected
        }
        check(ready == counts[app], ready)
        apps[app] = {
            "replicas": ready,
            "applicationPods": sum(
                v for k, v in ready.items() if not k.startswith("npg-")
            ),
        }
    runs = []
    for name in ("base", "base1", "base2"):
        folder = root / name
        if not (folder / "codes.json").exists():
            break
        check(read(folder / "codes.json") == [0, 0], name)
        run = measure(folder, fixtures, replica_counts=counts)
        run["perApp"] = {}
        for app in apps:
            ev = read(folder / app / "evidence.json")
            run["perApp"][app] = {
                "probes": len(ev["cleanup"]),
                "attempts": len(ev["samples"]),
                "stageSeconds": ev["stageSeconds"],
                "windowSeconds": ev["durationSeconds"],
                "totalDurationSeconds": ev["totalDurationSeconds"],
            }
        runs.append(run)
    return {
        "profile": profile,
        "node": nodes[0]["metadata"]["name"],
        "allocatable": nodes[0]["status"]["allocatable"],
        "kubernetes": read(root / "versions.json")["serverVersion"]["gitVersion"],
        "chart": [
            x["chart"] for x in read(root / "helm.json") if x["name"] == "cilium"
        ],
        "apps": apps,
        "verifiedRuns": len(runs),
        "baselineMeasurementsComplete": len(runs) == 3,
        "runs": runs,
    }


if __name__ == "__main__":
    result = audit(Path(sys.argv[1]))
    with Path(sys.argv[2]).open("x") as f:
        json.dump(result, f, indent=2)
    print(
        result["profile"],
        result["verifiedRuns"],
        [(r["seconds"], r["tn"], r["attempts"], r["controls"]) for r in result["runs"]],
    )
