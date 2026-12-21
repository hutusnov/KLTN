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


def check_final(path, workers):
    """Compare the final live snapshot with the original Deployment and policy specs."""
    items = read(path / "before.json")["items"]
    pods = read(path / "final-pods.json")["items"]
    policies = read(path / "final-policies.json")["items"]
    expected = {o["metadata"]["name"]: o["spec"] for o in items if o["kind"] == "NetworkPolicy"}
    check(
        len(policies) == len(expected)
        and {o["metadata"]["name"]: o["spec"] for o in policies} == expected,
        "Restored policies",
    )
    deployments = [d for d in items if d["kind"] == "Deployment"]
    check(len(deployments) == len(pods), "Pod count")
    hosts = {w["hostname"]: w["node"] for w in workers}
    used = set()
    for d in deployments:
        spec = d["spec"]
        selector = spec["selector"]["matchLabels"]
        matches = [pod for pod in pods if selector.items() <= pod["metadata"]["labels"].items()]
        check(len(matches) == spec["replicas"] == 1, "Replica count")
        pod = matches[0]
        used.add(pod["metadata"]["uid"])
        host = spec["template"]["spec"]["nodeSelector"]["kubernetes.io/hostname"]
        check(pod["spec"]["nodeName"] == hosts[host], "Final placement")
        status = pod["status"]
        check(
            status["phase"] == "Running"
            and not pod["metadata"].get("deletionTimestamp")
            and status["containerStatuses"]
            and all(c["ready"] and c["restartCount"] == 0 for c in status["containerStatuses"]),
            "Final container state",
        )
    check(len(used) == len(pods), "Pod mapped twice")
    return len(pods)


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
            count = check_final(path, scope[3]["worker"])
            table.append(
                dict(
                    archive=archive.name,
                    sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
                    case=case,
                    target=row["target"],
                    started=row["started"],
                    finalPods=count,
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
