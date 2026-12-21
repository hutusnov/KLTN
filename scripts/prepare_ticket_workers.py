"""Prepare both placement cases from frozen node and VM inventories, without cluster access."""
import hashlib
from ipaddress import ip_address
import json
from pathlib import Path
import sys

from scripts.run_ticket_slice import PLACEMENT, check, placement


def prepare(nodes, machines):
    items = nodes["items"]
    check(len(items) == len(machines) == 4, "Expected four nodes and four VMs")
    check(len(set(machines.values())) == 4 and all(isinstance(v, str) and v.strip()
          for v in machines.values()), "Distinct VM IDs required")
    roles = {"control": [], "worker": []}
    for node in items:
        meta, status = node["metadata"], node["status"]
        labels = meta["labels"]
        control = "node-role.kubernetes.io/control-plane" in labels
        ready = [c["status"] for c in status["conditions"] if c["type"] == "Ready"]
        check(ready == ["True"], "Node not ready")
        if not control:
            check(not node["spec"].get("unschedulable"), "Cordoned worker")
            check(not any(t["effect"] in ("NoSchedule", "NoExecute")
                          for t in node["spec"].get("taints", [])), "Tainted worker")
        ips = [a["address"] for a in status["addresses"]
               if a["type"] == "InternalIP" and ip_address(a["address"]).version == 4]
        check(len(ips) == 1 and ips[0] in machines, "Unmatched internal IPv4")
        vm = machines[ips[0]]
        provider = node["spec"].get("providerID")
        if provider:
            check(provider.split("/")[-1] == vm, "Provider ID mismatch")
        roles["control" if control else "worker"].append(dict(
            node=meta["name"], uid=meta["uid"], hostname=labels["kubernetes.io/hostname"],
            machine=vm, boot=status["nodeInfo"]["bootID"]))
    check(len(roles["control"]) == 1, "Expected one control plane")
    rows = roles["control"] + roles["worker"]
    for key in rows[0]:
        values = [r[key] for r in rows]
        check(all(isinstance(v, str) and v.strip() for v in values) and len(set(values)) == 4,
              f"Missing or repeated {key}")
    roles["worker"].sort(key=lambda r: r["machine"])
    hosts = [r["hostname"] for r in roles["worker"]]
    return dict(roles=roles, cases={case: placement(case, hostnames=hosts) for case in PLACEMENT})


if __name__ == "__main__":
    nodes, machines, output = map(Path, sys.argv[1:])
    inputs = [p.read_bytes() for p in (nodes, machines)]
    result = prepare(*(json.loads(b) for b in inputs))
    result["sha256"] = {k: hashlib.sha256(b).hexdigest()
                        for k, b in zip(("nodes", "machines"), inputs)}
    with output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
