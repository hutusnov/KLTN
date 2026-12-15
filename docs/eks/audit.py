"""Recheck all three baselines plus before/mutant/restored against the original CSV."""
import csv
import hashlib
import json
from pathlib import Path
import sys
import tarfile
from verify_archive import verify


def require(value, message):
    if not value:
        raise ValueError(message)


def audit(path):
    summary = verify(path)
    app = summary["application"]
    require(summary["status"] == "passed" and summary["cleanup"]["passed"] and
            summary["baselineAccepted"] and len(summary["baselineRuns"]) == 3, "Run not accepted")
    with Path(__file__).with_name("cases.csv").open(encoding="utf-8-sig") as f:
        cases = {row["case"]: row for row in csv.DictReader(f) if row["application"] == app}
    require(len(cases) == len(summary["cases"]) == 3 and
            set(cases) == {c["id"] for c in summary["cases"]}, "Case list mismatch")
    with tarfile.open(path) as tar:
        def read(name):
            return json.load(tar.extractfile(path.stem + "/" + name + ".json"))

        tam = read("inputs/tam")
        relations = {r["id"] for r in tam["relations"]}
        hashes = read("artifact-hashes")
        result = dict(application=app, run=path.stem, startedAt=summary["startedAt"],
                      finishedAt=summary["finishedAt"], commit=read("inputs/profile")["sourceCommit"],
                      sha256=path.with_suffix(".sha256").read_text().strip(),
                      files=len(hashes), inputs={k: v for k, v in hashes.items() if k.startswith("inputs/")},
                      baselines=[], cases=[], diagnosticOnly=True)

        def measure(folder, expected):
            report = read(folder + "/report")
            evidence = read(folder + "/evidence")
            oam = read(folder + "/oam")
            require(read(folder + "/tam") == tam and oam["apiVersion"] == tam["apiVersion"] == "netpolguard/v1alpha1", folder)
            rows = report["relations"]
            require(len(rows) == len(relations) == len(oam["attempts"]) == report["summary"]["fullyObservedRelations"]
                    and {r["relationId"] for r in rows} == relations, folder)
            actual = {r["relationId"]:r["classification"] for r in rows if r["classification"] != "match"}
            require(actual == expected and report["exitCode"] == int(bool(expected)), folder)
            return dict(artifact=folder, drift=actual, main=len(oam["attempts"]),
                        controls=sum(len(c["before"])+len(c["after"]) for c in evidence["sourceControls"]),
                        probeSeconds=evidence["durationSeconds"], totalSeconds=evidence["totalDurationSeconds"])

        for row in summary["baselineRuns"]:
            require(row["qualified"], "Baseline")
            result["baselines"].append(measure(row["artifact"], {}))
        for case in summary["cases"]:
            row = cases[case["id"]]
            require(case["passed"] and case["labelsAgree"] and int(row["relations"]) == len(relations), row)
            expected = {} if row["expected"] == "match" else {row["affected"]: row["expected"]}
            item = dict(case=case["id"], operator=row["operator"])
            for key in ("baselineBefore", "mutation", "baselineAfter"):
                run = case[key]
                require(run["qualified"], key)
                item[key] = measure(run["artifact"], expected if key == "mutation" else {})
            result["cases"].append(item)
    return result


if __name__ == "__main__":
    report = audit(Path(sys.argv[1]))
    with Path(sys.argv[2]).open("x", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
        f.write("\n")
