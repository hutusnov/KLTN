"""Inventory E4 policy locations and single-relation scope, without proposing patches."""
import csv
from pathlib import Path

from scripts.prepare_e4_candidates import APPS, ROOT, check, read, resource_key
from scripts.package_e4_review import FROZEN


def inventory():
    cohort = read(FROZEN)
    for app in APPS:
        folder = ROOT / ("applications/train-ticket/generated" if app == "train-ticket"
                         else "extended-candidates-v2/" + app)
        table = "train-ticket-static.csv" if app == "train-ticket" else "rq2-pilot.csv"
        with (ROOT.parent / "docs/experiments" / table).open(encoding="utf8") as f:
            history = {r["target"] for r in csv.DictReader(f)
                       if any(s.startswith(app + "/") for s in r["selected"].split())}
        prior = {c["mutation"]["resource"] for c in read(folder / "cases.json")}
        tam = read(folder / "tam.json")
        workloads = {w["id"]: w for w in tam["workloads"]}
        cases = next(g["cases"] for g in cohort["applications"] if g["application"] == app)
        policies = read(folder / "baseline.json")["items"]
        locations = {resource_key(p) for p in policies}
        check(len(locations) == len(policies) and prior <= locations, "Unexpected policy inventory")
        check(all(c["mutation"]["resource"] in locations for c in cases), "Unknown E4 policy")
        for obj in policies:
            name = obj["metadata"]["name"]
            key = resource_key(obj)
            dest = name.removeprefix("app-")
            check(obj["spec"]["podSelector"] == {"matchLabels": workloads[dest]["matchLabels"]}, key)
            relations = [r for r in tam["relations"] if r["destination"] == dest]
            grants = [r for r in relations if r["expected"] == "allow"]
            controls = [r for r in relations if r["expected"] == "deny" and r["source"] == "npg-outsider"]
            candidates = [c for c in cases if c["mutation"]["resource"] == key]
            multi = [c["id"] for c in candidates if len(c["preliminaryDrift"]) > 1]
            yield dict(application=app, resource=key, allowCount=len(grants), outsiderDenyCount=len(controls),
                       priorCase=key in prior, priorS2=name in history,
                       eligibleUnseen=bool(grants and controls and key not in prior and name not in history),
                       candidateCount=len(candidates), multiRelationCases=" ".join(multi))


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    rows = list(inventory())
    with parser.parse_args().output.open("x", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
