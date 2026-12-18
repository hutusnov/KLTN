"""Recompute a pending RQ1 sensitivity analysis only after comparing two completed forms."""
import argparse
from hashlib import sha256
from pathlib import Path

from netpolguard.mutations.corpus import digest
from scripts.compare_scale_reviews import review, load, filled
from scripts.prepare_s2 import save
from scripts.replay_rq1_ec2 import check, replay, ROOT


def worksheet(root, reports):
    """Only expose disputed labels after both completed reviews, never runtime outcomes."""
    rows = []
    for report in reports:
        app = report["application"]
        check(not report["flags"], f"{app}: review flagged")
        intent = {r["id"]: r["expected"] for r in load(root / "inputs" / app / "tam.json")["relations"]}
        for issue in report["unresolved"]:
            check(None not in (issue["left"], issue["right"]), "Missing label")
            rows.append(dict(application=app, **issue, intent=intent[issue["relation"]],
                             resolvedLabel=None, reasoning=None))
    check(rows, "No disputed labels")
    return dict(responseHashes={r["application"]: r["responseHashes"] for r in reports},
                resolvedBy=None, resolvedAt=None, disputes=rows)


def resolve(root, reports, document):
    template = worksheet(root, reports)
    check(isinstance(document, dict) and document.keys() == template.keys()
          and document["responseHashes"] == template["responseHashes"], "Resolution source mismatch")
    check(filled(document["resolvedBy"]) and filled(document["resolvedAt"]), "Missing resolution record")
    rows = document["disputes"]
    check(isinstance(rows, list) and len(rows) == len(template["disputes"]), "Incomplete resolution")
    choices = {}
    for actual, original in zip(rows, template["disputes"], strict=True):
        check(isinstance(actual, dict) and dict(actual, resolvedLabel=None, reasoning=None) == original,
              "Changed dispute")
        check(actual.get("resolvedLabel") in (original["left"], original["right"])
              and filled(actual.get("reasoning")), "Unresolved label or missing reasoning")
        choices[original["application"], original["case"], original["relation"]] = actual["resolvedLabel"]
    return choices


def responses(root, left, right, resolution=None):
    reports = review(root, left, right)
    choices = resolve(root, reports, resolution) if resolution is not None else {}
    labels, provenance = {}, {}
    for report in reports:
        app = report["application"]
        check((choices or not report["unresolved"]) and not report["flags"], f"{app}: review pending or flagged")
        folder = root / "inputs" / app
        pinned = ROOT.parents[2] / "benchmarks/extended-candidates-v2" / app
        for name in ("tam", "controls", "app", "baseline", "control-policies"):
            check(load(folder / (name + ".json")) == load(pinned / (name + ".json")), name)
        forms = []
        for directory, expected in zip((left, right), report["responseHashes"], strict=True):
            path = directory / (app + ".json")
            form = load(path)
            check(sha256(path.read_bytes()).hexdigest() == expected, "Response changed")
            forms.append({c["caseId"]: c["independentLabels"] for c in form["cases"]})
        for issue in report["unresolved"]:
            case, rid = issue["case"], issue["relation"]
            for answers in forms:
                answers[case][rid] = choices[app, case, rid]
        check(forms[0] == forms[1], "Response disagreement")
        for case, values in forms[0].items():
            key = app, digest(load(folder / case / "after.json")["items"])
            check(key not in labels, "Duplicate policy")
            labels[key] = values
        provenance[app] = dict(agreed=report["agreed"], resolved=len(report["unresolved"]),
                               responseHashes=report["responseHashes"])
    check(len(labels) == 18 and sum(map(len, labels.values())) == 432, "Incomplete review")
    return labels, provenance


def run(root, left, right, source, resolution=None):
    labels, provenance = responses(root, left, right, resolution)
    result = replay(source, reviewed=labels)
    if resolution is not None:
        result.update(labels="resolved-review-pending", resolutionDigest=digest(resolution))
    return dict(result, responses=provenance, decision="pending", evaluationEligible=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "left", "right", "source", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--resolution", type=Path)
    args = parser.parse_args()
    save(args.output, run(args.root, args.left, args.right, args.source,
                          load(args.resolution) if args.resolution else None))
