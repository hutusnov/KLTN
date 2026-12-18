"""Count distinct TAM relations affected by static Train Ticket predictions."""
from collections import Counter
import csv
import json

from scripts.rq2_extended_pilot import ROOT, check, digest, load, review_tam

DOCS = ROOT.parent / "docs/experiments"


def coverage(tam, rows):
    expected = {"train-ticket/" + r["id"]: {"allow": "under-permission", "deny": "over-permission"}[r["expected"]]
                for r in tam["relations"]}
    check(len(expected) == len(tam["relations"]), "Duplicate TAM relation")
    counts, sizes, directions = Counter(), Counter(), Counter()
    for row in rows:
        drift = json.loads(row["drift"])
        sizes[len(drift)] += 1
        for key, value in drift.items():
            check(key in expected and expected[key] == value, "Unknown relation or incompatible direction")
            counts[key] += 1
            directions[value] += 1
    return dict(cases=len(rows), distinct=len(counts), untouched=sorted(expected.keys() - counts.keys()),
                repeated={k: v for k, v in counts.items() if v > 1}, directions=directions,
                affectedPerCase=dict(sorted(sizes.items())))


def audit():
    _, tam, _ = load("train-ticket", 1)
    meta = json.loads((DOCS / "npguard-ticket.json").read_bytes())
    with (DOCS / "npguard-ticket.csv").open(encoding="utf8") as f:
        rows = list(csv.DictReader(f))
    check(len(rows) == 408, "Unexpected case count")
    output = {}
    for name, matrix in (("static", tam), ("review", review_tam(tam))):
        check(digest(matrix) == meta["tamDigests"][name], "TAM changed")
        with (DOCS / f"train-ticket-{name}.csv").open(encoding="utf-8-sig") as f:
            source = list(csv.DictReader(f))
        subset = [r for r in rows if r["tam"] == name]

        def identities(items):
            return {(r["target"], r["mutation"], r["afterSha256"]) for r in items}

        check(len(subset) == len(source) == len(identities(source)) == 204
              and identities(subset) == identities(source), "Missing or mismatched case")
        output[name] = coverage(matrix, subset)
    return output


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
