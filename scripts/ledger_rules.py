"""Replay frozen Ledger observations and screen the unchanged rule baseline offline."""
import hashlib
from pathlib import Path
import sys

import yaml

from netpolguard.remediation.core import propose_rule
from netpolguard.remediation.snapshot import assess
from scripts.compare_npguard_ticket import analyzer
from scripts.replay_ledger import ROOT, replay, read, save, check
from scripts.run_ledger import CASES

COMMIT = "340279b6445a261b73562f6fc72038f35bb09e1f"


def replacement(items, proposal):
    check(items.count(proposal["before"]) == 1, "Policy not uniquely bound")
    return [proposal["after"] if p == proposal["before"] else p for p in items]


def run(source, binary, dest):
    sha = hashlib.sha256(binary.read_bytes()).hexdigest()
    check(sha == read(ROOT / "docs/experiments/npguard-metadata.json")["binarySha256"], "Wrong analyzer")
    dest.mkdir()
    result = dict(observationCommit=COMMIT, methodRevision=read(ROOT / "research-design/ledger-holdout.json")["methodRevision"],
                  binarySha256=sha, cases={})
    for case in CASES:
        root = source / case / "trial"
        inputs, record = replay(root, case, COMMIT)
        tam, oam, policy = (inputs[k] for k in ("tam", "oam", "policy"))
        folder = dest / case
        folder.mkdir()
        row = dict(target=record["target"], inputs=record["sha256"], generated=False,
                   apiAccepted=None, runtimeVerified=None)
        result["cases"][case] = row
        try:
            proposal = propose_rule(tam, oam, policy, record["target"])
        except ValueError as exc:
            row["reason"] = str(exc)
            continue
        save(folder / "proposal.json", proposal)
        text = yaml.safe_dump(proposal["after"], sort_keys=False)
        (folder / "policy.yaml").write_text(text, encoding="utf8")
        check(yaml.safe_load(text) == proposal["after"], "YAML round trip")
        evidence = read(root / "reference/synthetic/evidence.json")
        verdict = assess(tam, oam, evidence, proposal)
        items = read(root / "after.json")["items"]
        analyze = analyzer(binary.resolve(), folder, "ledger", [], {"tam": tam})
        before = analyze("fault", items)["tam"]
        check(before == {"ledger/" + record["target"]: record["classification"]}, "Fault mismatch")
        after = analyze("candidate", replacement(items, proposal))["tam"]
        row.update(generated=True, yamlRoundTrip=True, snapshot=verdict, npguardBefore=before,
                   npguardAfter=after, predictedClean=not (after or verdict["remainingAlerts"] or verdict["newAlerts"]))
    save(dest / "summary.json", result)
    return result


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
