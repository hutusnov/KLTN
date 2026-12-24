"""Compare large concurrent requests with archived single-node allocatable ceilings."""
import hashlib
import json
from pathlib import Path
import sys
import io
import tarfile
import zipfile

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


RECOVERY = "NetPolGuard-S2-medium-recovered06.zip"
RECOVERY_SHA = "e3b078266f90eca061e924fdb872a6f5402ace2eae798461fd8ae06bc2c4d2e1"


def recovered_snapshot(archive, path):
    payload = archive.read_bytes()
    check(hashlib.sha256(payload).hexdigest() == RECOVERY_SHA, "Unexpected recovery archive")
    count = 0
    with zipfile.ZipFile(io.BytesIO(payload)) as z:
        for i in range(6):
            case = f"case{i:02}"
            with tarfile.open(fileobj=io.BytesIO(z.read(f"archives/{case}/data.tar.xz")), mode="r:xz") as t:
                for entry in t:
                    if entry.isfile():
                        relative = Path(entry.name).relative_to(Path("out") / case)
                        check((path / case / relative).read_bytes() == t.extractfile(entry).read(),
                              "Different recovery evidence " + entry.name)
                        count += 1
        with tarfile.open(fileobj=io.BytesIO(z.read("archives/context18/data.tar.xz")), mode="r:xz") as t:
            return t.extractfile("out/nodes.json").read(), count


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
        if name == "1712-medium-r1":
            raw, count = recovered_snapshot(parent.resolve().parent / RECOVERY, path)
            check(not source.exists() or raw == source.read_bytes(), "Conflicting snapshots")
            row.update(archive=RECOVERY, archiveSha256=RECOVERY_SHA, matchedFiles=count)
        elif source.is_file():
            raw = source.read_bytes()
        else:
            raw = None
        if raw is not None:
            row.update(sha256=hashlib.sha256(raw).hexdigest(), **compare(json.loads(raw), demand))
        else:
            row.update(missingSnapshot=True)
        rows.append(row)
    return dict(runtimeExecuted=False, demandExcludingSystem=demand, blocks=rows)


if __name__ == "__main__":
    save(Path(sys.argv[2]), audit(Path(sys.argv[1])))
