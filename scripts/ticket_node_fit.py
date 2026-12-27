"""Project Train Ticket requests onto recorded single-node capacities, offline."""
import argparse
import hashlib
from pathlib import Path

from scripts.audit_replica_demand import historical, read, check, ROOT
from scripts.single_node_scale import quantities
from scripts.prepare_s2 import save

DOCS = ROOT.parent / "docs/experiments"


def extract(parent):
    data = {}
    for key in ("s2-1712-small-r5", "s2-1812-m06", "s2-1812-m10", "s2-1812-m14"):
        path = parent / key / "out/nodes.json"
        node, = read(path)["items"]
        cap = node["status"]["allocatable"]
        data[key] = dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                         allocatable={k: cap[k] for k in ("cpu", "memory", "pods")})
    source = parent / "reconcile-main/results/single-node-20261212-01/capacity.json"
    system = read(source)
    requests = [items for _, items in system["systemRequests"]]
    check(len(requests) == system["systemPods"], "Missing system pods")
    return dict(nodes=data, systemSourceSha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                systemRequests=requests)


def project(data):
    version = historical()["currentOnSameCapacity"]
    demand = version["preflight"]
    requests = data["systemRequests"]
    cpu, ram = map(sum, zip(*(quantities(c) for items in requests for c in items)))
    rows = {}
    for key, node in data["nodes"].items():
        cap = node["allocatable"]
        check(cap["memory"].endswith("Ki"), "Unexpected memory unit")
        capacity = (int(cap["cpu"]) * 1000, int(cap["memory"][:-2]) / 1024, int(cap["pods"]))
        allowed = [a - b for a, b in zip(capacity, (demand["requiredAdditionalCpuMilli"],
                   demand["requiredAdditionalMi"], demand["additionalPods"]))]
        left = [a - b for a, b in zip(allowed, (cpu, ram, len(requests)))]
        rows[key] = dict(maxExistingRequests=allowed, projectedRemaining=left,
                         requestsFit=min(left) >= 0,
                         applicationAloneExceedsCpu=demand["applicationCpuMilli"] > capacity[0])
    return dict(runtimeExecuted=False, baselineAccepted=False, tamSha256=version["tamSha256"],
                units=["mCPU", "MiB", "Pods"], assumedSystem=[cpu, ram, len(requests)], nodes=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--extract", type=Path)
    args = parser.parse_args()
    save(args.output, extract(args.extract) if args.extract else project(read(DOCS / "ticket-node-input.json")))
