"""Recompute local lab summaries before joining the two historical pilot cases."""
import argparse
from datetime import datetime
import json
from pathlib import Path

from recheck import ROOT, audit, read, require, CASES, digest, validate_proposal, load_document


def elapsed(record):
    seconds = (datetime.fromisoformat(record["finishedAt"]) -
               datetime.fromisoformat(record["startedAt"])).total_seconds()
    require(seconds > 0, "invalid duration")
    return round(seconds, 3)


def summarize(tam, model_dir, rule_dir):
    inputs = {"model-import":model_dir,"rule-based":rule_dir}
    reports = {method:audit(tam,root,method) for method,root in inputs.items()}
    rows = {}
    ids = set()
    for case, target in CASES.items():
        ref = read(ROOT/"examples/runtime/model-proposals"/case/"proposal.json")
        rows[case] = row = {"target":target}
        for method, root in inputs.items():
            run, = [v for v in reports[method]["cases"] if v["case"] == case]
            proposal = read(root/(case+"-verified")/"proposal.json")
            _, patch = validate_proposal(proposal,load_document(tam))
            require(proposal["beforeSha256"] == ref["beforeSha256"]
                    and proposal["tamSha256"] == ref["tamSha256"], "inputs differ")
            measurements = run["phases"]
            primary = {k:measurements[k] for k in ("before","after","restored")}
            for record in measurements.values():
                require(record["runId"] not in ids, "duplicate measurement")
                ids.add(record["runId"])
            row[method] = dict(
                generationOam=proposal["oamSha256"], policyDigest=digest(patch),
                verificationSeconds=elapsed(run),
                verifiedAttempts=sum(r["summary"]["attemptCount"] for r in primary.values()),
                verifiedControls=sum(r["controls"] for r in primary.values()),
                matched={k:v["summary"]["match"] for k,v in primary.items()})
        row["samePolicy"] = row["model-import"]["policyDigest"] == row["rule-based"]["policyDigest"]
        row["sameGenerationOam"] = row["model-import"]["generationOam"] == row["rule-based"]["generationOam"]
    return dict(independentEvaluation=False, modelInvokedInLab=False,
                distinctMeasurements=len(ids), cases=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for param in ("tam","model","rule","output"):
        parser.add_argument(param,type=Path)
    args = parser.parse_args()
    report = summarize(args.tam,args.model,args.rule)
    with args.output.open("x",encoding="utf8") as out:
        json.dump(report,out,indent=2)
        out.write("\n")
