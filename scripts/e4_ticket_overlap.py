"""Compare fixed E4 candidates with observed Train Ticket cases, without inferring training exposure."""
import csv
from pathlib import Path
import sys

from scripts.e4_input_check import FROZEN, digest, policy, resource_key, rows
from scripts.ticket_archive_index import DOCS, check, read, initial
from scripts.run_ticket_slice import inputs


def observations():
    first = read(DOCS / "ticket-coverage.json")["trials"]
    for meta, t in zip(initial.trials(), first, strict=True):
        yield meta[3], t["case"], t["drift"]
    for t in read(DOCS / "ticket-combined-runtime.json")["trials"]:
        yield t["artifact"], t["case"], t["comparison"]["referenceDrift"]
    for p in read(DOCS / "ticket-group-order.json")["pairs"]:
        yield p["artifacts"][1], p["case"], p["drift"]


def classify(case, fingerprint, observed):
    target = case["mutation"]["resource"]
    expected = case["preliminaryDrift"]
    matches = dict(sameTarget=[], sameEffect=[], samePolicy=[])
    for name, key, sha, ids, drift in observed:
        if key != target:
            continue
        matches["sameTarget"].append(name)
        if expected and expected.keys() <= ids and expected == drift:
            matches["sameEffect"].append(name)
        if fingerprint == sha:
            matches["samePolicy"].append(name)
    return dict(case=case["id"], **{k: "|".join(v) for k, v in matches.items()})


def audit():
    frozen, = [g for g in read(FROZEN)["applications"] if g["application"] == "train-ticket"]
    fingerprints = {r["case"]: r["policySha256"] for r in rows()}
    with (DOCS / "ticket-archive-index.csv").open(encoding="utf8") as f:
        index = list(csv.DictReader(f))
    observed = []
    for name, case, drift in observations():
        files = inputs(case)
        before = {resource_key(p): p for p in files["before"]["items"] if p["kind"] == "NetworkPolicy"}
        after = {resource_key(p): p for p in files["after"]["items"] if p["kind"] == "NetworkPolicy"}
        check(before.keys() == after.keys(), "Policy inventory")
        key, = [k for k in after if before[k] != after[k]]
        ids = {r["id"] for r in files["tam"]["relations"]}
        check(ids == {r["id"] for r in index if name in r["fullPairs"].split("|")}, name)
        check(drift == {r["id"]: "under-permission" if r["expected"] == "allow" else "over-permission"
                        for r in index if name in r["driftPairs"].split("|")}, name)
        observed.append((name, key, digest(policy(after[key])), ids, drift))
    check(len(observed) == len({x[0] for x in observed}) == 34, "Incomplete replay")
    return [classify(c, fingerprints[c["id"]], observed) for c in frozen["cases"]]


if __name__ == "__main__":
    records = audit()
    with Path(sys.argv[1]).open("x", newline="", encoding="utf8") as out:
        writer = csv.DictWriter(out, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
