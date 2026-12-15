"""Offline lower bounds for one application at a time, using the pinned fixtures."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "benchmarks"
FIXED = {
    "teastore": {"teastore-db", "teastore-registry"},
    "online-boutique": {"redis-cart", "loadgenerator", "frontend"},
}
PROFILES = {
    "teastore": (1, 2, 6, 11),
    "online-boutique": (1, 3, 6),
    "train-ticket": (1,),
}


def load(app, replicas):
    if replicas not in PROFILES[app]:
        raise ValueError("Unknown profile")
    folder = (
        ROOT / "applications/train-ticket/generated"
        if app == "train-ticket"
        else ROOT / "extended-candidates-v2" / app
    )

    def read(name):
        return json.loads((folder / (name + ".json")).read_text(encoding="utf8"))

    manifest = read("app")
    for obj in manifest["items"]:
        if obj["kind"] != "Deployment":
            continue
        name = obj["metadata"]["name"]
        if app in FIXED and name not in FIXED[app] and not name.startswith("npg-"):
            obj["spec"]["replicas"] = replicas
    return manifest, read("tam"), read("controls")


def quantities(requests):
    cpu, memory = requests.get("cpu", "0m"), requests.get("memory", "0Mi")
    if not cpu.endswith("m") or not memory.endswith("Mi"):
        raise ValueError("Expected m and Mi in this cohort")
    return int(cpu[:-1]), int(memory[:-2])


def estimate(app, replicas, capacity):
    manifest, tam, controls = load(app, replicas)
    specs = {
        i["metadata"]["name"]: i["spec"]
        for i in manifest["items"]
        if i["kind"] == "Deployment"
    }
    counts = {k: v.get("replicas", 1) for k, v in specs.items()}
    workload = {w["id"]: counts[w["name"]] for w in tam["workloads"]}
    helpers = sum(n for k, n in counts.items() if k.startswith("npg-"))
    sources = {r["source"] for r in tam["relations"]} | {controls["listenerSource"]}
    probes = sum(workload[s] for s in sources)
    attempts = sum(
        workload[r["source"]] * workload[r["destination"]] for r in tam["relations"]
    )
    resources = [
        quantities(c.get("resources", {}).get("requests", {}))
        for k, v in specs.items()
        for c in v["template"]["spec"]["containers"]
        for _ in range(counts[k])
    ]
    resources.extend(quantities(c) for _, cs in capacity["systemRequests"] for c in cs)
    pods = sum(counts.values()) + probes + capacity["systemPods"]
    cpu = sum(x for x, _ in resources) + 5 * probes
    memory = sum(y for _, y in resources) + 16 * probes
    limits = capacity["allocatable"]
    excess = [
        k
        for k, v, limit in [
            ("pods", pods, int(limits["pods"])),
            ("cpu", cpu, int(limits["cpu"]) * 1000),
            ("memory", memory, int(limits["memory"].removesuffix("Ki")) / 1024),
        ]
        if v > limit
    ]
    return {
        "app": app,
        "replicas": counts,
        "applicationPods": sum(counts.values()) - helpers,
        "helpers": helpers,
        "probePods": probes,
        "systemPods": capacity["systemPods"],
        "totalPods": pods,
        "cpuMilli": cpu,
        "memoryMi": memory,
        "relations": len(tam["relations"]),
        "primaryAttempts": attempts,
        "controls": attempts * 5,
        "exceeds": excess,
    }


if __name__ == "__main__":
    cap = json.loads(Path(sys.argv[1]).read_text(encoding="utf8"))
    rows = [estimate(app, n, cap) for app, values in PROFILES.items() for n in values]
    with Path(sys.argv[2]).open("x", encoding="utf8") as out:
        json.dump(rows, out, indent=2)
    for r in rows:
        print(*(v for k, v in r.items() if k != "replicas"))
