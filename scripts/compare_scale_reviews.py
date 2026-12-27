"""Compare two sets of human review forms without reading runtime or candidate labels."""
import argparse
import hashlib
import json
import unicodedata
from pathlib import Path


def require(value, name):
    if not value:
        raise ValueError(name)


def filled(value):
    return isinstance(value, str) and bool(value.strip())


def reviewer_id(name):
    return " ".join(unicodedata.normalize("NFC", name).casefold().split())


def reasoning_signature(form):
    """Compare free text only, independent of case order and submitted labels."""
    def normalize(text):
        return " ".join(unicodedata.normalize("NFC", text).casefold().split())

    return (normalize(form["baselineReasoning"]),
            sorted((c["caseId"], normalize(c["reasoning"])) for c in form["cases"]))


def load_with_hash(path):
    raw = path.read_bytes()
    def unique(entries):
        result = dict(entries)
        require(len(entries) == len(result), f"Duplicate key in {path}")
        return result
    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique), hashlib.sha256(raw).hexdigest()


def load(path):
    return load_with_hash(path)[0]


def compare(template, left, right, *, intent=None):
    application = template["application"]
    expected = {c["caseId"]: set(c["independentLabels"]) for c in template["cases"]}
    if intent is not None:
        require(all(ids == intent.keys() for ids in expected.values()) and
                set(intent.values()) <= {"allow", "deny"}, "Invalid TAM intent")
    forms = []
    flags = []
    for f in (left, right):
        require(f["application"] == application and f["inputManifestSha256"] ==
                template["inputManifestSha256"], "Wrong input")
        for k in ("reviewer", "reviewedAt", "baselineReasoning"):
            require(filled(f[k]), k)
        require(f["evaluationEligible"] is False, "Eligibility must remain pending")
        require("draftSlot" not in f and f.get("decision", "pending") == "pending",
                "Draft or altered review decision")
        if "decision" in template:
            require(f.get("decision") == "pending", "Missing pending decision")
        exposure = f["priorExposureToCandidateLabels"]
        require(isinstance(exposure, bool) or filled(exposure), "Declare prior exposure")
        if exposure is not False:
            flags.append("check-exposure")
        if f["baselineMatchesIntent"] is not True:
            flags.append("check-baseline")
        cases = {c["caseId"]: c for c in f["cases"]}
        require(len(f["cases"]) == len(cases) and cases.keys() == expected.keys(), "Case set")
        for key, c in cases.items():
            labels = c["independentLabels"]
            require(labels.keys() == expected[key] and filled(c["reasoning"]), key)
            require(type(c["apiValid"]) is bool and filled(c["category"]), key)
            require(all(v in ("match","over-permission","under-permission",None)
                        for v in labels.values()), key)
            if not c["apiValid"]:
                require(all(v is None for v in labels.values()), key)
                flags.append(key + "/invalid-api")
            if c["uncertainties"]:
                flags.append(key + "/uncertainty")
        forms.append(cases)
    require(reviewer_id(left["reviewer"]) != reviewer_id(right["reviewer"]),
            "Same reviewer")
    issues = []
    agreed = 0
    breakdown = dict(bothMatch=0, bothOver=0, bothUnder=0, incompatible=0, missing=0, different=0)
    exact_cases = []
    flagged_drift = 0
    for key in sorted(expected):
        a, b = (f[key] for f in forms)
        prior_issues = len(issues)
        for field in ("category", "apiValid"):
            if a[field] != b[field]:
                flags.append(key + "/" + field)
        for rid in sorted(expected[key]):
            x, y = (c["independentLabels"][rid] for c in (a, b))
            if any(value in ("over-permission", "under-permission") for value in (x, y)):
                flagged_drift += 1
            conflicts = []
            if intent is not None:
                impossible = "over-permission" if intent[rid] == "allow" else "under-permission"
                conflicts = [side for side, label in (("left", x), ("right", y)) if label == impossible]
            if conflicts:
                breakdown["incompatible"] += 1
                flags.append(key + "/direction")
                issues.append(dict(case=key, relation=rid, left=x, right=y,
                                   expected=intent[rid], incompatible=conflicts))
            elif x is not None and x == y:
                agreed += 1
                breakdown[{"match": "bothMatch", "over-permission": "bothOver",
                           "under-permission": "bothUnder"}[x]] += 1
            else:
                breakdown["missing" if None in (x, y) else "different"] += 1
                issues.append(dict(case=key, relation=rid, left=x, right=y))
        if len(issues) == prior_issues:
            exact_cases.append(key)
    same_drift = breakdown["bothOver"] + breakdown["bothUnder"]
    agreement = dict(total=sum(breakdown.values()), counts=breakdown,
                     identicalLabelCases=exact_cases, driftMarkedByEither=flagged_drift,
                     sameCompatibleDrift=same_drift,
                     driftOverlap=same_drift / flagged_drift if flagged_drift else None)
    return dict(application=application, agreed=agreed, unresolved=issues, agreement=agreement,
                flags=sorted(set(flags)), evaluationEligible=False, decision="pending")


def review(root, left, right, *, e4=False):
    results = []
    reviewers = None
    apps = ("teastore", "online-boutique", "train-ticket") if e4 else ("teastore", "online-boutique")
    for app in apps:
        name = app + ".json"
        template = load(root/"forms"/"slot-1"/name)
        inputs = root/"inputs"/app
        manifest = inputs/"input-hashes.json"
        entries, fingerprint = load_with_hash(manifest)
        require(fingerprint == template["inputManifestSha256"], app)
        for item, sha in entries.items():
            p = (inputs/item).resolve()
            require(p.is_relative_to(inputs.resolve()) and hashlib.sha256(p.read_bytes()).hexdigest() == sha, item)
        relations = load(inputs / "tam.json")["relations"]
        intent = {r["id"]: r["expected"] for r in relations}
        require(len(intent) == len(relations), "Duplicate TAM relation")
        ids = set(intent)
        if e4:
            expected = {f"E4-{i:02}" for i in range(1, 11)}
            require(template["application"] == app and len(template["cases"]) == 10 and
                    {c["caseId"] for c in template["cases"]} == expected, app)
            require(all(set(c["independentLabels"]) == ids for c in template["cases"]), app)
            require(set(entries) == {k + ".json" for k in
                    expected | {"baseline", "tam", "control-policies", "labels"}}, app)
        else:
            expected = {f"case-{i:02}" for i in range(1, 10)}
            require(template["application"] == app and len(template["cases"]) == 9 and
                    {c["caseId"] for c in template["cases"]} == expected, app)
            require(len(ids) == {"teastore": 21, "online-boutique": 27}[app] and
                    all(set(c["independentLabels"]) == ids for c in template["cases"]), app)
            require(set(entries) == {k + "/after.json" for k in expected} |
                    {"app.json", "tam.json", "baseline.json", "controls.json", "control-policies.json"}, app)
        forms, hashes = zip(*(load_with_hash(d/name) for d in (left, right)))
        result = compare(template, *forms, intent=intent)
        if not e4:
            identities = tuple(reviewer_id(f["reviewer"]) for f in forms)
            require(reviewers is None or reviewers == identities,
                    "Inconsistent RQ1 reviewer across applications in the same folder")
            reviewers = identities
            if reasoning_signature(forms[0]) == reasoning_signature(forms[1]):
                result["flags"] = sorted(set(result["flags"]) | {"check-identical-reasoning"})
        result["responseHashes"] = list(hashes)
        results.append(result)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "left", "right", "output"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--e4", action="store_true", help="Require all three E4 applications")
    parser.add_argument("--worksheet", action="store_true", help="Prepare disputed RQ1 cells only")
    args = parser.parse_args()
    require(not (args.worksheet and args.e4), "RQ1 only")
    report = review(args.root, args.left, args.right, e4=args.e4)
    if args.worksheet:
        from scripts.replay_rq1_reviews import worksheet
        report = worksheet(args.root, report)
    with args.output.open("x", encoding="utf8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
