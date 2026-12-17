"""Cross-check source identities, replica coverage and paired inventories in frozen S1 archives."""
import argparse
import csv
import json
from ipaddress import ip_address
import tarfile
from collections import Counter
from pathlib import Path

from scripts.replay_s2_ec2 import APPS, ROOT, match_archive
from scripts.score_single_node import check, read


def distinct_endpoints(originals, probes):
    """A probe may share a workload identity, never the original Pod or its IP."""
    def addresses(inventory):
        pods = [p for group in inventory.values() for p in group]
        uids = {p["uid"] for p in pods}
        ips = {ip_address(p["ip"]) for p in pods}
        check(all(uids) and len(uids) == len(ips) == len(pods), "Repeated Pod UID or IP")
        return uids, ips

    original_ids, original_ips = addresses(originals)
    probe_ids, probe_ips = addresses(probes)
    check(original_ids.isdisjoint(probe_ids) and original_ips.isdisjoint(probe_ips),
          "Probe shares a Pod UID or IP with an application")


def identity(e, tam):
    ns = {w["id"]: w["namespace"] for w in tam["workloads"]}
    originals, probes = e["originalInventory"], e["sourceInventory"]
    check(e["status"] == "complete" and e["inventoryStable"] and e["barrierBefore"] == e["barrierAfter"], "Unstable")
    distinct_endpoints(originals, probes)
    ids = {x["podUID"]: x["identity"] for node in e["barrierBefore"] for x in node["endpoints"]}
    mapping = {(m["namespace"], m["probeName"]): m["originalUID"] for m in e["sourceMapping"]}
    check(len(mapping) == len(e["sourceMapping"]) == sum(map(len, probes.values())), "Mapping size")
    cleanup = Counter((c["namespace"], c["name"]) for c in e["cleanup"] if c["deleted"] is True)
    check(cleanup == Counter(mapping.keys()) and len(cleanup) == len(e["cleanup"]), "Cleanup")
    sources = {r["source"] for r in tam["relations"]} | {e["controlConfig"]["listenerSource"]}
    check({k for k, v in probes.items() if v} == sources, "Source set")
    for w, group in originals.items():
        check(group and all(p["namespace"] == ns[w] for p in group), "Original namespace")
    for w in sources:
        by_uid = {p["uid"]: p for p in originals[w]}
        copied = []
        for p in probes[w]:
            uid = mapping[p["namespace"], p["name"]]
            check(uid in by_uid and uid != p["uid"], "Wrong original")
            copied.append(uid)
            check(all(p[k] == by_uid[uid][k] for k in ("namespace", "labels", "node")), "Source metadata")
            check(ids[uid] is not None and ids[uid] == ids[p["uid"]], "Cilium identity")
        check(sorted(copied) == sorted(by_uid) and len(copied) == len(originals[w]), "Replica mapping")
    expected = Counter((r["source"], p["uid"], r["destination"], q["uid"], r["port"], r["protocol"])
                       for r in tam["relations"] for p in probes[r["source"]] for q in originals[r["destination"]])
    actual = Counter((s["source"], s["sourcePod"], s["destination"], s["destinationPod"], s["port"], s["protocol"])
                     for s in e["samples"])
    check(expected == actual and all(v == 1 for v in actual.values()), "Socket sample outside declared pairs")
    controls = e["controlConfig"]
    witnesses = {p["uid"] for p in probes[controls["listenerSource"]]}
    sentinel = controls["sentinel"]
    targets = {p["uid"] for p in e["controlInventory"] if p["namespace"] == sentinel["namespace"]
               and all(p["labels"].get(k) == v for k, v in sentinel["podSelector"].items())}
    check(len(targets) == 1 and len(e["controlInventory"]) == 1, "Sentinel selection")
    for sample in e["samples"]:
        protocol = sample["protocol"]
        for stage, kinds in (("before", ["listener", "network-allow", "network-deny"]),
                             ("after", ["listener", "network-allow"])):
            rows = sample["controlEvidence"][stage]
            check(Counter(r["kind"] for r in rows) == Counter(kinds), "Control count")
            for r in rows:
                check(r["healthy"] is True and r["protocol"] == protocol, "Control failed")
                if r["kind"] == "listener":
                    check(r["sourceUID"] in witnesses and r["destinationUID"] == sample["destinationPod"]
                          and r["port"] == sample["port"], "Listener target")
                else:
                    port = controls["ports"][protocol][r["kind"].removeprefix("network-")]
                    check(r["sourceUID"] == sample["sourcePod"] and r["destinationUID"] in targets
                          and r["port"] == port, "Sentinel target")
    return len(mapping), len(actual)


def pair(src, row, hashes, tams):
    case = "case%02d" % int(row["index"])
    path = src / row["block"] / case / "data.tar.xz"
    match_archive(path, hashes[row["profile"]][row["block"]][case])
    prefix = f"out/{case}/"
    found = {}
    with tarfile.open(path, "r|xz") as ar:
        for m in ar:
            if m.name.startswith(prefix) and m.name.endswith("/evidence.json"):
                mode, app, _ = m.name[len(prefix):].split("/")
                check(m.isfile() and (mode, app) not in found, m.name)
                found[mode, app] = json.load(ar.extractfile(m))
    target = row["application"]
    check(target in APPS and len(found) == 6, path)
    total = Counter(pairs=1)
    for app in APPS:
        for mode in ("full-matrix", "change-aware", "restored"):
            e = found[mode, app]
            if mode == "change-aware" and app != target:
                check(e["status"] == "not-run" and e["reason"] == "empty-logical-plan" and
                      not any(e.get(k) for k in ("samples", "sourceInventory", "sourceMapping")), path)
                total["emptyPlans"] += 1
                continue
            check(e["selection"]["tamSha256"] == tams[app]["digest"], path)
            check(e["controlConfig"] == tams[app]["controls"], path)
            n, attempts = identity(e, tams[app]["tam"])
            for r in tams[app]["tam"]["relations"]:
                if r["source"] != r["destination"]:
                    continue
                key = f'{mode}/{app}/{r["id"]}/'
                for sample in e["samples"]:
                    if all(sample[k] == r[k] for k in ("source", "destination", "port", "protocol")):
                        total[key + sample["outcome"]] += 1
            total[mode + "Pods"] += n
            total[mode + "Attempts"] += attempts
            total[mode + "Controls"] += 5 * attempts
    ref, selected = found["full-matrix", target], found["change-aware", target]
    for field in ("originalInventory", "controlInventory", "policySnapshot"):
        if ref[field] != selected[field]:
            total[field + "Changes"] += 1
    return total


def audit(src):
    from netpolguard.oam import tam_digest
    from scripts.single_node_scale import load
    tams = {}
    for app in APPS:
        _, tam, controls = load(app, 1)
        tams[app] = {"tam": tam, "digest": tam_digest(tam), "controls": controls}
    hashes = {p: read(ROOT / (p + "-archives.json"))["archives"] for p in ("small", "medium")}
    totals = {p: Counter() for p in hashes}
    seen, exceptions = set(), []
    with (ROOT / "pairs.csv").open(encoding="utf8") as f:
        for row in csv.DictReader(f):
            key = (row["profile"], row["round"], row["application"], row["case"])
            check(key not in seen, key)
            seen.add(key)
            counts = pair(src, row, hashes, tams)
            totals[row["profile"]].update(counts)
            changes = [k for k in counts if k.endswith("Changes")]
            if changes:
                exceptions.append({"pair": key, "changes": changes})
    check(all(t["pairs"] == 90 for t in totals.values()), "Missing pairs")
    return {"profiles": totals, "differences": exceptions}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.source), indent=2))
