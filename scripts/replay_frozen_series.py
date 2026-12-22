"""Recompute the four frozen RQ3 outcomes from extracted GitHub artifacts."""

import hashlib
import json
from pathlib import Path
import sys

from scripts.tea_patch_trial import check, read, replay

SOURCE = "eb375849fa738ef5a63939f6d85801bec277ed2d"
PROPOSALS = "89c41ba8501faae1449537edfa27b5e0238f3f3f"


def check_files(folder):
    hashes = {}
    for line in (folder / "SHA256SUMS").read_text(encoding="utf8").splitlines():
        digest, name = line.split("  ./", 1)
        check(name not in hashes, "Repeated path")
        hashes[name] = digest
    actual = {
        p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in folder.rglob("*")
        if p.is_file() and p != folder / "SHA256SUMS"
    }
    check(hashes and actual == hashes, "Changed or missing artifact files")


def summarize(folder):
    check_files(folder)
    for name, value in (
        ("source-commit.txt", SOURCE),
        ("proposal-commit.txt", PROPOSALS),
        ("execute.exit", "0"),
        ("replay.exit", "0"),
    ):
        check((folder / name).read_text().strip() == value, name)
    screen = read(folder / "screened.json")
    app, method = screen["application"], screen["method"]
    check(app in ("tea", "catalog") and method in ("model", "rule"), "Unexpected trial")
    trial = folder / "trial"
    result = replay(trial, app == "catalog", method)
    check(result == read(trial / "verified.json") and result["run"]["commit"] == SOURCE, "Replay")
    check(
        all(screen[key] == result[key] for key in ("proposalDigest", "stagedSnapshot")), "Changed input"
    )
    stages = result["stages"]
    check(len(stages) == 10 and stages["rollback"]["drift"] == stages["reference"]["drift"], "Rollback")
    check(not stages["restore"]["drift"] and not stages["restore-extra"]["drift"], "Restore")
    return dict(
        artifact=folder.name,
        application=app,
        method=method,
        proposal=result["proposalDigest"],
        policy=result["apiAcceptance"]["policySha256"],
        stages=len(stages),
        attempts=sum(row["attempts"] for row in stages.values()),
        before=stages["reference"]["drift"],
        after=stages["fixed"]["drift"],
        diagnosticBefore=stages["reference-extra"]["drift"],
        diagnosticAfter=stages["fixed-extra"]["drift"],
        outcome=result["repairOutcome"],
    )


def compare(rows):
    pairs = {(r["application"], r["method"]): r for r in rows}
    check(len(pairs) == len(rows) == 4, "Four distinct trials required")
    for app in ("tea", "catalog"):
        a, b = (pairs[app, m] for m in ("rule", "model"))
        check(
            a["before"] == b["before"] and a["diagnosticBefore"] == b["diagnosticBefore"],
            "Different faults",
        )
    return sorted(rows, key=lambda r: (r["application"], r["method"]))


if __name__ == "__main__":
    rows = compare([summarize(Path(f)) for f in sys.argv[2:]])
    with Path(sys.argv[1]).open("x", encoding="utf8") as out:
        json.dump(rows, out, indent=2)
        out.write("\n")
