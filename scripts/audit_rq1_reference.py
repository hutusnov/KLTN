"""Audit the original 18-case reference separately from runtime observations."""
from pathlib import Path
import csv
import json
import subprocess
import sys
import tarfile

from netpolguard.mutations.corpus import digest
from scripts.compare_scale_reviews import review, load
from scripts.replay_s2_ec2 import APPS, INPUT, match_archive
from scripts.replay_rq1_ec2 import ROOT, replay, check
from scripts.prepare_s2 import save


def compare_static(expected, rows):
    check(len(rows) == len(expected) and {r["case"] for r in rows} == expected.keys(), "Case set")
    for row in rows:
        # Never consume fullMatrix or agrees in the NP-Guard comparison.
        check(row["static"] == expected[row["case"]], row["case"])


def audit(packet, source):
    version = "c8cc1973"
    docs = ROOT.parent
    with (ROOT / "pairs.csv").open() as f:
        blocks = sorted({r["block"] for r in csv.DictReader(f)})
    for block in blocks:
        match_archive(source / block / "input.tgz", INPUT)
    forms = [packet / slot / "output" for slot in ("slot-1", "slot-2")]
    reports = review(packet, *forms)
    labels, expected, checks = {}, {}, []
    with tarfile.open(source / blocks[0] / "input.tgz") as archive:
        for app in APPS:
            folder = packet / "inputs" / app
            for name in ("tam", "baseline", "control-policies", "app", "controls"):
                check(load(folder / (name + ".json")) ==
                      json.load(archive.extractfile(f"{app}/{name}.json")), name)
            cases = json.load(archive.extractfile(app + "/cases.json"))
            pinned = subprocess.check_output(["git", "show",
                f"{version}:benchmarks/extended-candidates-v2/{app}/cases.json"])
            check(json.loads(pinned) == cases, "Different pre-run reference")
            mapped = {digest(load(p / "after.json")["items"]): p.name for p in folder.glob("case-*")}
            answers = [{c["caseId"]: c["independentLabels"] for c in load(d / (app + ".json"))["cases"]}
                       for d in forms]
            for case in cases:
                key = app + "/" + case["id"]
                sha = case["afterSha256"]
                ref = case["expected"]["labels"]
                labels[app, sha] = ref
                expected[key] = {app + "/" + k: v for k, v in ref.items()
                                 if v != "match" and (app, k) != ("teastore", "r008")}
                if app == "teastore":
                    check(next(r for r in load(folder / "tam.json")["relations"] if r["id"] == "r008")["expected"] == "allow" and ref["r008"] == "match", "Excluded relation changed")
                checks.append(dict(case=key, form=mapped[sha],
                                   formDifferences=[sorted(k for k in ref if ref[k] != a[mapped[sha]][k])
                                                    for a in answers]))
    check(len(labels) == len(expected) == 18, "Incomplete coverage")
    for name in ("npguard-comparison", "npguard-medium-r1"):
        compare_static(expected, load(docs / (name + ".json")))
    return labels, dict(referenceCommit=version, inputSha256=INPUT, blocks=blocks,
                        excluded="teastore/r008", checks=checks,
                        formFlags={r["application"]: r["flags"] for r in reports},
                        manualReview="pending", evaluationEligible=False)


def confirm(report, record):
    check(record["referenceCommit"] == report["referenceCommit"] and
          record["inputSha256"] == report["inputSha256"], "Reference changed")
    check(record["relation"] == report["excluded"] == "teastore/r008" and
          record["label"] == "match" and record["expected"] == "allow" and
          record["scope"] == "EC2-18" and record["reviewer"].strip() and record["date"],
          "Invalid manual confirmation")
    check(not any(any(row["formDifferences"]) for row in report["checks"]), "Label conflict")
    check(all(flag.endswith("/category") for flags in report["formFlags"].values()
              for flag in flags), "Additional review required")
    return dict(report, manualReview=record, evaluationEligible=True, scope="EC2-18")


if __name__ == "__main__":
    packet, source, output = map(Path, sys.argv[1:])
    labels, report = audit(packet, source)
    metrics = replay(source, reviewed=labels)
    previous = load(ROOT.parent / "rq1-replay.json")
    metrics["labels"] = "preliminary"
    check(metrics == previous, "Archived metrics differ")
    record = load(ROOT.parents[2] / "research-design/rq1-r008.json")
    report = confirm(report, record)
    metrics["labels"] = "pre-run-reference-verified"
    save(output, dict(report, replay=metrics))
