"""Cross-reference the extended S2 simulations and two separate kind trials."""
import csv
import json
import sys
from pathlib import Path

from scripts.score_single_node import check

BASE = Path(__file__).resolve().parents[1] / "docs/experiments"


def coverage(root):
    def read(name):
        return json.loads((root / name).read_bytes())

    with (root / "s2-relation-map.csv").open(encoding="utf8") as stream:
        rows = [r for r in csv.DictReader(stream) if r["profile"] == "small"]
    relations = {r["relation"] for r in rows}
    check(len(relations) == len(rows) == 44, "Extended map")
    static = read("npguard-extended.json")
    cases = {r["case"]: r for r in static}
    check(len(cases) == len(static) == 48, "Duplicate or missing case")
    result = []
    for row in rows:
        key = row["relation"]
        app, rid = key.split("/")
        dest = row["destination"]
        case = cases[f"{app}/app-{dest}/" + row["mutation"]]
        excluded = key in case["excludedModel"]
        prediction = case["excludedModel"] if excluded else case["static"]
        check(case["static"] == case["model"] and key not in case["omittedByS2"]
              and prediction[key] == row["predicted"], key)
        outcome = "outside-two-trials"
        source = {"teastore-recommender": "tea-recommender-runtime.json",
                  "productcatalogservice": "catalog-runtime.json"}.get(dest)
        if source:
            trial = read(source)
            c = trial["comparison"]
            check(trial["stages"]["restore"]["exitCode"] == 0 and
                  c["referenceDrift"] == c["selectedDrift"] and
                  not c["disagreementOnTested"] and rid not in c["untested"], key)
            outcome = c["selectedDrift"].get(rid, "match")
            expected = row["predicted"] if row["mutation"] == "missing-rule" else "match"
            check(outcome == expected, key)
        result.append(dict(relation=key, destination=dest, simulatedMutation=row["mutation"],
                           simulatedDrift=row["predicted"], npGuard="excluded" if excluded else prediction[key],
                           kindMissingRule=outcome, evidence=source or ""))
    return result


if __name__ == "__main__":
    records = coverage(BASE)
    with Path(sys.argv[1]).open("x", encoding="utf8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
