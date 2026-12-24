"""Cross-check original workload and sentinel identities across paired S2 runs."""
import csv
import hashlib
import json
import tarfile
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


DOCS = Path(__file__).resolve().parents[1] / "docs/experiments/s2-medium-final"


def archived(folder, case, hashes):
    name = f"archives/{case}/data.tar.xz"
    source = folder / name
    check(hashlib.sha256(source.read_bytes()).hexdigest() == hashes[name], "Archive mismatch")
    files = {}
    with tarfile.open(source, "r:xz") as bundle:
        for member in bundle:
            if member.name.endswith(("/order.json", "/evidence.json", "/tam.json", "/elapsed.json", ".time.json")):
                check(member.isfile() and member.name not in files, member.name)
                files[member.name] = json.load(bundle.extractfile(member))
    return lambda path: files[path.relative_to(folder).as_posix()]


def audit(parent, *, complete=False, observe=None, observe_pair=None):
    seen = set()
    blocks = list(zip(DIRS, BLOCKS, strict=True))
    if complete:
        with (DOCS / "pairs.csv").open(encoding="utf8") as f:
            schedule = list(csv.DictReader(f))
        check(len(schedule) == 90, "Expected five medium rounds")
        blocks.extend((f"med-r{n}-{i:02}", (n, i, i+9)) for n in range(2, 6) for i in (0, 9))
    for block, (name, (n, first, last)) in enumerate(blocks, 1):
        medium = block > 6
        extra = medium and n > 1
        if extra:
            refs = [r for r in schedule if int(r["round"]) == n]
            check([int(r["index"]) for r in refs] == list(range(18)), "Medium slots")
            lines = (DOCS / f"s2-{name}.sha256").read_text().splitlines()
            hashes = {path: digest for digest, path in (line.split() for line in lines)}
        else:
            refs = reference(n, medium)
        for i in range(first, last):
            path = parent / ("s2-" + name) / "out" / f"case{i:02}"
            load = archived(path.parent.parent, path.name, hashes) if extra else read
            order = load(path / "order.json")
            check(sorted(order["order"]) == sorted([FULL, S2]), "Strategy order")
            check((order["round"], order["index"], order["key"], order["order"][0])
                  == (n, i, refs[i]["case"], refs[i]["first"]), path)
            target = order["key"].split("/")[0]
            counts = {}
            for app in ("teastore", "online-boutique"):
                records = {}
                for stage in (FULL, S2, "restored"):
                    e = load(path / stage / app / "evidence.json")
                    check(e["runId"] not in seen and e["selection"]["strategy"] == (S2 if stage == S2 else FULL), path)
                    seen.add(e["runId"])
                    if observe and stage != "restored":
                        observe(medium, order, stage, app, e, load(path / stage / app / "tam.json"))
                    if stage == S2 and app != target:
                        check(e["status"] == "not-run" and e["reason"] == "empty-logical-plan"
                              and not e.get("samples") and not e["selection"]["relationIds"], path)
                        continue
                    records[stage] = endpoints(e)
                check(records[FULL] == records["restored"], (path, app, "restore"))
                if app == target:
                    check(records[FULL] == records[S2], (path, app, S2))
                counts[app] = len(records[FULL])
            if observe_pair:
                observe_pair(path, load, order, medium, block)
            yield ("medium" if medium else "small", n, i, order["key"], counts[target], sum(counts.values()))


if __name__ == "__main__":
    check(sys.argv[3:] in ([], ["--complete"]), "Expected optional --complete")
    rows = list(audit(Path(sys.argv[1]), complete=bool(sys.argv[3:])))
    with Path(sys.argv[2]).open("x", newline="", encoding="utf8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["profile", "round", "index", "case", "pairedEndpoints", "restoredEndpoints"])
        writer.writerows(rows)
