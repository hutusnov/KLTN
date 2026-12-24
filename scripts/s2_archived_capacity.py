"""Compare large concurrent requests with archived single-node allocatable ceilings."""
import hashlib
import json
from pathlib import Path
import sys

from netpolguard.experiments.runner import cpu_milli, memory_mi
from scripts.s2_endpoint_identity import BLOCKS, DIRS, check
from scripts.s2_worker_requests import LARGE, groups, save


def compare(snapshot, demand):
    nodes = snapshot["items"]
    check(len(nodes) == 1, "Expected one archived node")
    limits = nodes[0]["status"]["allocatable"]
    capacity = dict(pods=int(limits["pods"]), cpuMilli=cpu_milli(limits["cpu"]),
                    memoryMi=memory_mi(limits["memory"]))
    deficit = {k: max(0, v - capacity[k]) for k, v in demand.items()}
    return dict(allocatable=capacity, minimumShortfall=deficit,
                ruledOutBeforeSystem=any(deficit.values()))


def audit(parent):
    bundles = groups(LARGE)
    demand = {k: sum(row[k] for row in bundles.values()) for k in ("pods", "cpuMilli", "memoryMi")}
    blocks = list(zip(DIRS, BLOCKS, strict=True))
    blocks.extend((f"med-r{n}-{i:02}", (n, i, i+9)) for n in range(2, 6) for i in (0, 9))
    rows = []
    for name, (n, start, end) in blocks:
        path = parent / ("s2-" + name) / "out"
        check(all((path / f"case{i:02}").is_dir() for i in range(start, end)), "Missing block " + name)
        row = dict(block=name, round=n, pairs=end-start)
        source = path / "nodes.json"
        if source.is_file():
            raw = source.read_bytes()
            row.update(sha256=hashlib.sha256(raw).hexdigest(), **compare(json.loads(raw), demand))
        else:
            row.update(missingSnapshot=True)
        rows.append(row)
    return dict(runtimeExecuted=False, demandExcludingSystem=demand, blocks=rows)


if __name__ == "__main__":
    save(Path(sys.argv[2]), audit(Path(sys.argv[1])))
