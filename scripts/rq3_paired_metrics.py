"""Report paired development trials without counting JSON artifacts as generated YAML."""
import json
from pathlib import Path
import subprocess
import sys
import yaml

from scripts.replay_frozen_series import PROPOSALS, check, compare, summarize, read
from scripts.prepare_s2 import save


def original(path):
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


def evaluate(folder):
    row = summarize(folder)
    app, method = row["application"], row["method"]
    path = app + "/proposal.json" if method == "model" else app + "-rule.json"
    proposal = json.loads(original(path))
    check(proposal == read(folder / "trial/frozen.json"), "Frozen proposal mismatch")
    policy = proposal["after"]
    source = original(app + "/candidate.yaml") if method == "model" else yaml.safe_dump(policy)
    check(yaml.safe_load(source) == policy, "YAML differs from submitted policy")
    receipt = read(folder / "trial/verified.json")["apiAcceptance"]
    check(receipt["uid"] and receipt["policySha256"] == row["policy"], "API receipt")
    return row, dict(artifact=folder.name, application=app, method=method,
                     yamlCheck="original" if method == "model" else "round-trip",
                     apiAccepted=True, **classify(row))


if __name__ == "__main__":
    pairs = [evaluate(Path(arg)) for arg in sys.argv[2:]]
    compare([row for row, _ in pairs])
    results = sorted([r for _, r in pairs], key=lambda r: r["artifact"])
    totals = {m: {k: sum(r[k] for r in results if r["method"] == m)
                  for k in ("apiAccepted", "targetsRestored", "verifiedInTam", "allMeasuredRestored")}
              for m in ("model", "rule")}
    save(Path(sys.argv[1]), dict(scope="two-development-cases", trialsPerMethod=2,
                                proposalCommit=PROPOSALS, totals=totals, results=results))
