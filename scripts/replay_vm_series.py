"""Replay the six measured pairs without a cluster. Raw archives stay outside Git."""

import hashlib
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory

from scripts.replay_vm_placement import verify
from scripts.run_ticket_slice import check, read

CASES = {
    "ticketfirst": ("same1", "config-same"),
    "ticketsecond": ("cross1", "config-cross"),
    "teafirst": ("tea1", "teastore:same"),
    "teasecond": ("tea2", "teastore:cross"),
    "obfirst": ("boutique1", "online-boutique:same"),
    "obsecond": ("boutique2", "online-boutique:cross"),
}


def series(root):
    common = None
    table = []
    for name, (folder, case) in CASES.items():
        archive = root / (name + ".tgz")
        with TemporaryDirectory() as tmp:
            with tarfile.open(archive) as tar:
                check(all(x.isdir() or x.isfile() for x in tar), "Unexpected archive member")
                tar.extractall(tmp, filter="data")
            path = Path(tmp) / folder
            row = verify(path)
            check(row["case"] == case, "Wrong placement")
            scope = (row["commit"], row["kubernetes"], row["cilium"], read(path / "roles.json"))
            if common is None:
                common = scope
            check(scope == common, "Cluster or version changed")
            full, selected = [row["stages"][s] for s in ("reference", "selected")]
            pods = read(path / "final-pods.json")["items"]
            deployments = [d for d in read(path / "before.json")["items"] if d["kind"] == "Deployment"]
            check(
                len(pods) == len(deployments) and all(d["spec"]["replicas"] == 1 for d in deployments),
                "Scale",
            )
            table.append(
                dict(
                    archive=archive.name,
                    sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
                    case=case,
                    target=row["target"],
                    started=row["started"],
                    finalPods=len(pods),
                    drift=row["result"]["referenceDrift"],
                    stages=row["stages"],
                    reductionPercent=round(100 * (1 - selected["seconds"] / full["seconds"]), 2),
                )
            )
    return dict(commit=common[0], kubernetes=common[1], cilium=common[2], trials=table)


if __name__ == "__main__":
    result = series(Path(sys.argv[1]))
    with Path(sys.argv[2]).open("x", encoding="utf8") as out:
        json.dump(result, out, indent=2)
        out.write("\n")
