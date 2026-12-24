"""Cross-reference the extended S2 simulations and two separate kind trials."""
import csv
import json
import sys
from pathlib import Path

from scripts.score_single_node import check

BASE = Path(__file__).resolve().parents[1] / "docs/experiments"


def validate_trial(trial, tam, app, destination):
    """Require a complete partition before interpreting an absent alert as a match."""
    relations = tam["relations"]
    ids = {r["id"] for r in relations}
    tested = {r["id"] for r in relations if r["destination"] == destination}
    comp = trial["comparison"]
    omitted = comp["untested"]
    for rid in sorted(tested.intersection(omitted)):
        raise ValueError(f"{app}/{rid}: unexpectedly untested")
    check(len(ids) == len(relations) and tested and len(omitted) == len(set(omitted))
          and set(omitted) == ids - tested, f"{destination}: incomplete partition")
    for name, code in (("open", 0), ("baseline", 0), ("reference", 1),
                       ("selected", 1), ("restore", 0)):
        stage = trial["stages"][name]
        size = len(tested if name == "selected" else ids)
        check(stage["exitCode"] == code and stage["relations"] == size
              and stage["attempts"] >= size, f"{destination}: invalid {name}")
    expected = {r["id"]: "under-permission" for r in relations
                if r["id"] in tested and r["expected"] == "allow"}
    check(comp["referenceDrift"] == comp["selectedDrift"] == expected
          and not comp["omittedDrift"] and not comp["disagreementOnTested"]
          and comp["sameDirectionRecall"] == 1 and trial["predictionMatches"] is True,
          f"{destination}: inconsistent missing-rule evidence")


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
    validated = {}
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
            trial = validated[source] if source in validated else read(source)
            c = trial["comparison"]
            check(trial["stages"]["restore"]["exitCode"] == 0 and
                  c["referenceDrift"] == c["selectedDrift"] and
                  not c["disagreementOnTested"] and rid not in c["untested"], key)
            if source not in validated:
                tam = read(root.resolve().parents[1] / "benchmarks/extended-candidates-v2" / app / "tam.json")
                validate_trial(trial, tam, app, dest)
                validated[source] = trial
            outcome = c["selectedDrift"].get(rid, "match")
            expected = row["predicted"] if row["mutation"] == "missing-rule" else "match"
            check(outcome == expected, key)
        result.append(dict(relation=key, destination=dest, simulatedMutation=row["mutation"],
                           simulatedDrift=row["predicted"], npGuard="excluded" if excluded else prediction[key],
                           kindMissingRule=outcome, evidence=source or ""))
    check(len(validated) == 2, "Missing archived trial")
    return result


if __name__ == "__main__":
    records = coverage(BASE)
    with Path(sys.argv[1]).open("x", encoding="utf8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
