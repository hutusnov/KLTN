"""Read-only comparison of a medium R1 recovery snapshot. No cluster access."""
import argparse
import json
from pathlib import Path
import re

from netpolguard.runtime.dedicated import MARKER, pod_manifest
from scripts.prepare_s2 import check, prepare, read

NS = "kltn-s4-teastore"
APP = "kltn-s4-online-boutique"
PREFIX = "npg-bc4f6d446f1e-"
NAMES = {PREFIX + str(i) for i in range(32)}


def inspect_pods(items, sources):
    runs, seen, owners, ids = set(), set(), set(), set()
    result = []
    for pod in items:
        m = pod["metadata"]
        name = m["name"]
        marker = m.get("annotations", {}).get(MARKER)
        if not name.startswith(PREFIX) and marker is None:
            continue
        check(name in NAMES and name not in seen and m["namespace"] == NS, "Unexpected probe")
        check(re.fullmatch("[0-9a-f]{32}", marker or "") and name.startswith("npg-" + marker[:12] + "-"),
              "Missing or inconsistent marker")
        uid = m["uid"]
        check(uid and uid not in ids and uid not in sources and m["resourceVersion"], "Invalid identity")
        owner, = m["ownerReferences"]
        check(owner["uid"] in sources and owner["uid"] not in owners, "Unknown or repeated source")
        source = sources[owner["uid"]]
        expected = pod_manifest(source, {"spec": {}}, marker, name, cpu_limit="1000m")
        check(m["labels"] == source["labels"] and m["ownerReferences"] == expected["metadata"]["ownerReferences"],
              "Source mismatch")
        spec = pod["spec"]
        for key in ("nodeName", "automountServiceAccountToken", "restartPolicy", "readinessGates"):
            check(spec[key] == expected["spec"][key], "Unexpected Pod settings")
        container, = spec["containers"]
        check(all(container[k] == expected["spec"]["containers"][0][k] for k in ("name", "image", "command")),
              "Unexpected container")
        runs.add(marker)
        ids.add(uid)
        owners.add(owner["uid"])
        seen.add(name)
        result.append({"name": name, "uid": uid, "resourceVersion": m["resourceVersion"]})
    check(len(runs) <= 1, "Multiple probe runs")
    return {"verifiedPods": result, "absentFromSnapshot": sorted(NAMES - seen)}


def inspect(root, policy, pods=None):
    plan = prepare("medium")
    row = read(root / "case06/order.json")
    check(row == plan["schedule"][6] and row["key"] == "online-boutique/extra-peer", "Wrong trial")
    before, after = read(root / "before.json"), read(root / "case06/after.json")
    check(before == plan["before"] and after == plan["cases"][row["key"]]["after"], "Changed inputs")
    def target(docs):
        obj, = [x for x in docs if x.get("kind", "NetworkPolicy") == "NetworkPolicy"
                and x["metadata"]["namespace"] == APP and x["metadata"]["name"] == "app-adservice"]
        return obj
    original, changed, live = target(before), target(after), target(policy["items"])
    check(live["spec"] in (original["spec"], changed["spec"]), "Unrecognized policy")
    report = {"policy": "baseline" if live["spec"] == original["spec"] else "mutant",
              "baselineSpec": original["spec"], "podOwnershipChecked": pods is not None}
    if pods is not None:
        ev = read(root / "case05/restored/teastore/evidence.json")
        uids = {p["originalUID"] for p in ev["sourceMapping"]}
        sources = {p["uid"]: p for group in ev["originalInventory"].values() for p in group
                   if p["namespace"] == NS and p["uid"] in uids}
        check(len(sources) == 32, "Incomplete reference inventory")
        report.update(inspect_pods(pods["items"], sources))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("policy", type=Path)
    parser.add_argument("--pods", type=Path)
    args = parser.parse_args()
    print(json.dumps(inspect(args.root, read(args.policy), read(args.pods) if args.pods else None), indent=2))
