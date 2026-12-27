"""Bind unchanged ingress rules to the archived static permission deltas."""
import json
import sys
from pathlib import Path

from netpolguard.remediation.core import digest, require


DOCS = Path(__file__).resolve().parents[1] / "docs/experiments"


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def retained(base, fault, candidate):
    def scope(policy):
        return {**policy, "spec": {k: v for k, v in policy["spec"].items() if k != "ingress"}}

    require(scope(base) == scope(fault) == scope(candidate), "Policy scope differs")
    old, broken, fixed = [p["spec"].get("ingress", []) for p in (base, fault, candidate)]
    return [rule for rule in broken if rule not in old and rule in fixed]


def audit(root):
    manifest = read(DOCS / "rq3-sandbox.json")
    delta = read(DOCS / "rq3-rule-delta.json")
    require(manifest["archiveSha256"] == delta["archiveSha256"], "Source mismatch")
    counts = {r["case"]: r["counts"] for r in delta["cases"]}
    rows = {}
    for row in manifest["cases"]:
        key = row["case"]
        folder = root / row["folder"]
        base = read(folder / "base.json")["items"]
        fault = read(folder / "fault.json")
        candidate = read(folder / "candidate-reference.json")
        for name, obj in (("base", base), ("fault", fault), ("candidate", candidate)):
            require(digest(obj) == row[name], key + " " + name)
        original, = [p for p in base if p["kind"] == "NetworkPolicy"
                     and p["metadata"]["name"] == fault["metadata"]["name"]]
        rows[key] = dict(retainedRules=retained(original, fault, candidate),
                         remainingExtra=counts[key]["remainingExtra"], newExtra=counts[key]["newExtra"])
    require(len(rows) == len(counts) == len(manifest["cases"]) == len(delta["cases"]), "Cases")
    return rows


if __name__ == "__main__":
    result = audit(Path(sys.argv[1]))
    with Path(sys.argv[2]).open("x", encoding="utf8") as stream:
        print(json.dumps(result, indent=2), file=stream)
