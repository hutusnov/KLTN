"""Plan complete incoming TAM groups. No runtime observations are inferred."""
import csv
from pathlib import Path
import sys

from scripts.ticket_runtime_coverage import DOCS, SOURCE, check, read, summarize

SUPPORT = {"npg-sentinel", "npg-witness", "npg-outsider"}


def plan(tam, evidence, limit=15):
    summary = summarize(evidence["trials"], tam)
    check(summary == evidence["summary"], "Coverage differs from trials")
    missing = set(summary["missing"])
    relations = tam["relations"]
    names = {w["id"] for w in tam["workloads"]}
    groups = {}
    for r in relations:
        dst = r["destination"]
        check({dst, r["source"]} <= names, "Unknown endpoint")
        groups.setdefault(dst, SUPPORT | {dst}).add(r["source"])
    targets = {r["destination"] for r in relations if r["id"] in missing}
    batches = []
    assigned = {}
    for dst in sorted(targets, key=lambda d: (-len(groups[d]), d)):
        required = groups[dst]
        check(len(required) <= limit, f"Incomplete group for {dst}")
        fits = [(len(required - b), i) for i, b in enumerate(batches) if len(required | b) <= limit]
        if not fits:
            batches.append(set())
        i = min(fits)[1] if fits else len(batches) - 1
        batches[i].update(required)
        assigned[dst] = i + 1
    return sorted((assigned[r["destination"]], r["id"], r["source"], r["destination"],
                   r["port"], r["protocol"], r["expected"], "pending" if r["id"] in missing else "repeat")
                  for r in relations if r["destination"] in targets)


def write(path):
    rows = plan(read(SOURCE / "tam.json"), read(DOCS / "ticket-coverage.json"))
    with path.open("x", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow("batch id source destination port protocol expected scope".split())
        writer.writerows(rows)


if __name__ == "__main__":
    write(Path(sys.argv[1]))
