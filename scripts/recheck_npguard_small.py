"""Reproject archived NP-Guard outputs and compare only to full probes."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

import yaml

from scripts.compare_npguard import project
from scripts.prepare_s2 import ROOT, check, prepare, save

DOCS = ROOT.parent / "docs/experiments"
SKIP = "teastore/r008"


def compare(predictions, rows):
    check(len(rows) == len(predictions) and {r["case"] for r in rows} == predictions.keys(),
          "Missing or duplicate case")
    mismatches, excluded = {}, {}
    for row in rows:
        case = row["case"]
        ref = json.loads(row["referenceDrift"])
        if SKIP in ref:
            excluded[case] = ref.pop(SKIP)
        if ref != predictions[case]:
            mismatches[case] = dict(static=predictions[case], full=ref)
    return dict(agreements=len(rows) - len(mismatches), differences=mismatches,
                excludedDrift=excluded)


def audit(source):
    plan = prepare("small")
    skip = [a + "/" + r["id"] for a, d in plan["inputs"].items()
            for r in d["tam"]["relations"] if r["source"] == r["destination"]]
    check(skip == [SKIP], "Changed self relations")
    with ZipFile(source) as z:
        check(len(z.namelist()) == len(set(z.namelist())), "Duplicate archive member")
        meta = json.loads(z.read("metadata.json"))

        def predict(name, resources):
            files = {}
            for key in ("connections.json", "diagnostic.log", "input.yaml"):
                raw = z.read(name + "/" + key)
                check(hashlib.sha256(raw).hexdigest() == meta["snapshots"][name][key], name)
                files[key] = raw
            check(not files["diagnostic.log"].strip(), name)
            check(list(yaml.safe_load_all(files["input.yaml"])) == resources, name)
            return project(plan["inputs"], json.loads(files["connections.json"]))

        check(not predict("baseline", plan["before"]), "Baseline drift")
        predictions = {k: predict(k.replace("/", "_"), v["after"]) for k, v in plan["cases"].items()}
    published = json.loads((DOCS / "npguard-comparison.json").read_bytes())
    check(predictions == {r["case"]: r["static"] for r in published}, "Static reference changed")
    rounds = []
    for n in range(1, 6):
        path = DOCS / ("s2-small-r1/pairs.csv" if n == 1 else
                       f"s2-small-r{23 if n <= 3 else 45}/pairs-r{n}.csv")
        with path.open(encoding="utf8") as stream:
            rows = list(csv.DictReader(stream))
        expected = [(r["index"], r["key"], r["order"][0]) for r in plan["schedule"] if r["round"] == n]
        check([(int(r["index"]), r["case"], r["first"]) for r in rows] == expected, path)
        rounds.append(dict(round=n, **compare(predictions, rows)))
    return dict(archiveSha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                excluded=skip, cases=len(predictions), rounds=rounds)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    save(args.output, audit(args.archive))
