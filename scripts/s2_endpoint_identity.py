"""Cross-check original workload and sentinel identities across paired S2 runs."""
import csv
import sys
from pathlib import Path

from scripts.s2_shared_costs import BLOCKS, FULL, S2, check, read, reference

DIRS = ("1612-small-r1", "1712-small-r2", "1712-small-r3", "1712-small-r3b",
        "1712-small-r4", "1712-small-r5", "1712-medium-r1", "1812-m06", "1812-m10", "1812-m14")


def endpoints(e):
    nodes = e["barrierBefore"]
    check(e["status"] == "complete" and e["inventoryStable"] is True and nodes == e["barrierAfter"],
          "Unstable measurement")
    pods = [p for group in e["originalInventory"].values() for p in group] + e["controlInventory"]
    expected = {p["uid"]: p["node"] for p in pods}
    check(len(expected) == len(pods) and expected, "Missing or duplicate workload")
    found = {}
    for node in nodes:
        for item in node["endpoints"]:
            uid = item["podUID"]
            if uid not in expected:
                continue
            check(uid not in found and node["node"] == expected[uid] and node["agentUID"]
                  and item["revision"] >= node["repositoryRevision"] and item["endpointId"]
                  and type(item["identity"]) is int and item["identity"] > 0, "Bad endpoint record")
            found[uid] = (node["node"], node["agentUID"], item["endpointId"], item["identity"])
    check(found.keys() == expected.keys(), "Endpoint coverage")
    return found


def audit(parent):
    seen = set()
    for block, (name, (n, first, last)) in enumerate(zip(DIRS, BLOCKS, strict=True), 1):
        medium = block > 6
        refs = reference(n, medium)
        for i in range(first, last):
            path = parent / ("s2-" + name) / "out" / f"case{i:02}"
            order = read(path / "order.json")
            check((order["round"], order["index"], order["key"], order["order"][0])
                  == (n, i, refs[i]["case"], refs[i]["first"]), path)
            target = order["key"].split("/")[0]
            counts = {}
            for app in ("teastore", "online-boutique"):
                records = {}
                for stage in (FULL, S2, "restored"):
                    e = read(path / stage / app / "evidence.json")
                    check(e["runId"] not in seen and e["selection"]["strategy"] == (S2 if stage == S2 else FULL), path)
                    seen.add(e["runId"])
                    if stage == S2 and app != target:
                        check(e["status"] == "not-run" and e["reason"] == "empty-logical-plan"
                              and not e.get("samples") and not e["selection"]["relationIds"], path)
                        continue
                    records[stage] = endpoints(e)
                check(records[FULL] == records["restored"], (path, app, "restore"))
                if app == target:
                    check(records[FULL] == records[S2], (path, app, S2))
                counts[app] = len(records[FULL])
            yield ("medium" if medium else "small", n, i, order["key"], counts[target], sum(counts.values()))


if __name__ == "__main__":
    rows = list(audit(Path(sys.argv[1])))
    with Path(sys.argv[2]).open("x", newline="", encoding="utf8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["profile", "round", "index", "case", "pairedEndpoints", "restoredEndpoints"])
        writer.writerows(rows)
