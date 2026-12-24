"""Report paired development trials without counting JSON artifacts as generated YAML."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import yaml

from scripts.replay_frozen_series import PROPOSALS, check, compare, summarize, read
from scripts.prepare_s2 import save


ORIGINALS = {
    "tea/proposal.json": "0ad95f1cb0bcd4357f70105bbe76da9b1b9f62c184c90e12e07c4c247a7ed064",
    "tea/candidate.yaml": "2c19b161c3dfda81729220f51678169b890c60b4c25b59c912f06e4b6e377e29",
    "tea-rule.json": "7377e046417f5db1028e0e636d31af18fc70f219775e3b077608632e48a323bc",
    "catalog/proposal.json": "45789bbdd4802b393cf93da6120c7ffc60dddbc8e9ddb08384390dd456832fe4",
    "catalog/candidate.yaml": "36fa1a22500c4ea1c7116e2fefe625a897d2ddbb8c2c01c4d0282228fa7549c0",
    "catalog-rule.json": "5b66fa28acd64b547b6daab739bcdc2a7b3f0810c16e45e01276c6233c76dbbf"
}


def original(path, folder=None):
    if folder is not None:
        check(path in ORIGINALS, "Unknown proposal")
        data = (folder / path).read_bytes()
        check(hashlib.sha256(data).hexdigest() == ORIGINALS[path], "Original proposal digest")
        return data
    return subprocess.check_output(["git", "show", f"{PROPOSALS}:docs/sprint-8/grouped/trial/{path}"])


def classify(row):
    before, after = row["before"], row["after"]
    outside, remaining = row["diagnosticBefore"], row["diagnosticAfter"]
    check(before and row["outcome"]["completeEvidence"], "Missing evidence")
    fixed = not (before.keys() & after.keys())
    new = sorted(k for k in after if before.get(k) != after[k])
    extra = sorted(k for k in remaining if outside.get(k) != remaining[k])
    return dict(targetsRestored=fixed, newInTam=new, newOutsideTam=extra,
                persistentOutsideTam=sorted(k for k in remaining if outside.get(k) == remaining[k]),
                verifiedInTam=fixed and not new, allMeasuredRestored=not after and not remaining)


def evaluate(folder, originals=None):
    row = summarize(folder)
    app, method = row["application"], row["method"]
    path = app + "/proposal.json" if method == "model" else app + "-rule.json"
    proposal = json.loads(original(path, originals))
    check(proposal == read(folder / "trial/frozen.json"), "Frozen proposal mismatch")
    policy = proposal["after"]
    source = original(app + "/candidate.yaml", originals) if method == "model" else yaml.safe_dump(policy)
    check(yaml.safe_load(source) == policy, "YAML differs from submitted policy")
    receipt = read(folder / "trial/verified.json")["apiAcceptance"]
    check(receipt["uid"] and receipt["policySha256"] == row["policy"], "API receipt")
    return row, dict(artifact=folder.name, application=app, method=method,
                     yamlCheck="original" if method == "model" else "round-trip",
                     apiAccepted=True, **classify(row))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--originals", type=Path, help="Six files exported from " + PROPOSALS)
    parser.add_argument("output", type=Path)
    parser.add_argument("folders", type=Path, nargs=4)
    args = parser.parse_args()
    pairs = [evaluate(folder, args.originals) for folder in args.folders]
    compare([row for row, _ in pairs])
    results = sorted([r for _, r in pairs], key=lambda r: r["artifact"])
    totals = {m: {k: sum(r[k] for r in results if r["method"] == m)
                  for k in ("apiAccepted", "targetsRestored", "verifiedInTam", "allMeasuredRestored")}
              for m in ("model", "rule")}
    save(args.output, dict(scope="two-development-cases", trialsPerMethod=2,
                                proposalCommit=PROPOSALS, totals=totals, results=results))
