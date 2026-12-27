"""Measure modeled policy changes inside and outside the declared Train Ticket TAMs."""
import csv
import json
from pathlib import Path
import sys

from scripts.compare_npguard_ticket import ROOT, load, review_tam, check, digest, read


def changed_pairs(before, after, target, port):
    removed = {pair for pair in before.keys() | after.keys() if before.get(pair) != after.get(pair)}
    check(removed and all(dst == target and before.get((src, dst)) == f"TCP {port}"
                          and (src, dst) not in after for src, dst in removed), target)
    return removed


def edges(path):
    rows = json.loads((path / "connections.json").read_bytes())
    result = {(r["src"], r["dst"]): r["conn"] for r in rows}
    check(len(rows) == len(result), "Duplicate pair")
    return result


def run(folder, output):
    app = "train-ticket"
    _, tam, _ = load(app, 1)
    variants = {"static": tam, "review": review_tam(tam)}
    meta = read(folder / "metadata.json")
    reference = read(ROOT.parent / "docs/experiments/npguard-ticket.json")
    for key in reference.keys() - {"start", "end"}:
        check(meta[key] == reference[key], key)
    names = {w["id"]: f'{w["namespace"]}/{w["name"]}[Deployment]' for w in tam["workloads"]}
    policies = read(ROOT / "applications/train-ticket/generated/baseline.json")["items"]
    check(digest(policies) == meta["baselineDigest"], "Baseline")
    before = edges(folder / "baseline")
    results = []
    with (folder / "comparison.csv").open(encoding="utf8") as f:
        rows = [r for r in csv.DictReader(f) if r["mutation"] == "missing-rule"]
    for policy in policies:
        name = policy["metadata"]["name"]
        target = policy["spec"]["podSelector"]["matchLabels"]["app"]
        port = policy["spec"]["ingress"][0]["ports"][0]["port"]
        cases = [r for r in rows if r["target"] == name]
        check(len(cases) == 2 and len({r["afterSha256"] for r in cases}) == 1, name)
        removed = changed_pairs(before, edges(folder / cases[0]["afterSha256"]), names[target], port)
        check(all(src in names.values() for src, _ in removed), target)
        item = dict(target=target, tcpPort=port, removed=len(removed))
        for key, matrix in variants.items():
            check(digest(matrix) == meta["tamDigests"][key], key)
            declared = {(names[r["source"]], names[r["destination"]]): app + "/" + r["id"]
                        for r in matrix["relations"] if r["protocol"] == "TCP" and r["port"] == port}
            hits = removed.intersection(declared)
            drift = json.loads(next(r["drift"] for r in cases if r["tam"] == key))
            check({declared[k]: "under-permission" for k in hits} == drift, target)
            item[key] = len(hits)
            item[key + "Outside"] = len(removed - hits)
        results.append(item)
    check(len(results) == 68 and len(rows) == 136, "Incomplete study")
    with output.open("x", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
