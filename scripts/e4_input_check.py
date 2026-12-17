"""Check frozen E4 policy inputs only. No OAM, model or proposal generation."""
import csv
import sys
from pathlib import Path

from netpolguard.remediation.core import policy
from scripts.package_e4_review import FROZEN
from scripts.prepare_e4_candidates import ROOT, apply_mutation, check, digest, generate, read, resource_key


def inspect_target(tam, current, rid, destination):
    doc = policy(current)
    workloads = {w["id"]: w for w in tam["workloads"]}
    matches = [r for r in tam["relations"] if r["id"] == rid]
    check(len(matches) == 1 and matches[0]["destination"] == destination, "Wrong target")
    src, dst = (workloads[matches[0][k]] for k in ("source", "destination"))
    check(src["namespace"] == dst["namespace"] == doc["metadata"]["namespace"], "Namespace")
    check(doc["spec"]["podSelector"] == {"matchLabels": dst["matchLabels"]}, "Selector")
    return matches[0]


def rows():
    frozen = read(FROZEN)
    check(frozen == generate(), "Frozen inputs changed")
    for group in frozen["applications"]:
        app = group["application"]
        path = ROOT / ("applications/train-ticket/generated" if app == "train-ticket"
                       else "extended-candidates-v2/" + app)
        tam = read(path / "tam.json")
        base = read(path / "baseline.json")["items"]
        for case in group["cases"]:
            mutation = case["mutation"]
            changed = apply_mutation(base, mutation)
            check(digest(changed) == case["afterSha256"], case["id"])
            current, = [p for p in changed if resource_key(p) == mutation["resource"]]
            r = inspect_target(tam, current, case["targetRelationId"], case["destination"])
            yield dict(case=case["id"], target=r["id"], source=r["source"], destination=r["destination"],
                       protocol=r["protocol"], port=r["port"], policySha256=digest(policy(current)))


if __name__ == "__main__":
    records = list(rows())
    with Path(sys.argv[1]).open("x", encoding="utf8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
