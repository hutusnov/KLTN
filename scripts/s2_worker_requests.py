"""Offline per-worker request accounting for pinned fixtures, not a scheduler."""
from collections import Counter
from pathlib import Path
import sys

from scripts.s2_large_plan import LARGE
from scripts.prepare_s2 import load, save, check
from scripts.single_node_scale import quantities


def groups(profiles):
    bundles = {}
    for app, factor in profiles.items():
        manifest, tam, controls = load(app, factor)
        sources = {r["source"] for r in tam["relations"]} | {controls["listenerSource"]}
        names = {w["name"] for w in tam["workloads"] if w["id"] in sources}
        deployments = {x["metadata"]["name"]: x["spec"] for x in manifest["items"]
                       if x["kind"] == "Deployment"}
        check(names <= deployments.keys() and len(names) == len(sources), "Unresolved probe source")
        for name, dep in deployments.items():
            spec = dep["template"]["spec"]
            check(not ({"initContainers", "overhead", "nodeName", "nodeSelector", "affinity",
                        "topologySpreadConstraints", "resources"} & spec.keys()), "Unsupported Pod constraints")
            requests = [quantities(c["resources"]["requests"]) for c in spec["containers"]]
            probe = int(name in names)
            for i in range(dep.get("replicas", 1)):
                key = f"{app}/{name}/{i}"
                bundles[key] = dict(probes=probe, pods=1+probe,
                                    cpuMilli=sum(c for c, m in requests)+5*probe,
                                    memoryMi=sum(m for c, m in requests)+16*probe)
    return bundles


def project(bundles, assignment, free):
    check(set(assignment) == set(bundles) and set(assignment.values()) <= free.keys(), "Bad placement")
    usage = {k: Counter() for k in free}
    for key, node in assignment.items():
        usage[node].update(bundles[key])
    result = {}
    for node, capacity in free.items():
        check(set(capacity) == {"cpuMilli", "memoryMi", "pods"} and
              all(type(v) is int and v >= 0 for v in capacity.values()), "Bad capacity")
        balance = {k: v - usage[node][k] for k, v in capacity.items()}
        result[node] = dict(requests=dict(usage[node]), remaining=balance,
                            shortfall={k: -v for k, v in balance.items() if v < 0})
    return result


def scenario(profiles):
    bundles = groups(profiles)
    # Hypothetical free resources after system and reservation costs.
    free = {str(i): dict(cpuMilli=7000, memoryMi=14000, pods=90) for i in range(3)}
    ordered = sorted(bundles)
    even = {key: str(i % 3) for i, key in enumerate(ordered)}
    skew = {key: ("0" if i % 2 == 0 else str(1+i//2 % 2)) for i, key in enumerate(ordered)}
    return dict(profiles=profiles, free=free, roundRobin=project(bundles, even, free),
                halfOnFirst=project(bundles, skew, free))


if __name__ == "__main__":
    save(Path(sys.argv[1]), dict(runtimeExecuted=False, paired=scenario(LARGE),
                                 ticket=scenario({"train-ticket": 1})))
