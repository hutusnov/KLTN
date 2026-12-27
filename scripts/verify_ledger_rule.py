"""Verify a pinned Ledger rule proposal only on disposable kind infrastructure."""
from pathlib import Path
import subprocess
import sys
import time
import yaml

from netpolguard.remediation.core import digest, propose_rule
from netpolguard.remediation.snapshot import assess
from scripts.run_ledger import Trial, CONFIG, CASES, prepare, ROOT, check, read, save


def candidate(files, case, oam, evidence):
    pin = read(ROOT / "docs/experiments/ledger-rule-static.json")["cases"][case]
    check(pin["predictedClean"] is True, "Static screen failed")
    items = files["after"]["items"]
    policy, = [p for p in items if digest(p) == pin["inputs"]["policy"]]
    proposal = propose_rule(files["tam"], oam, policy, pin["target"])
    verdict = assess(files["tam"], oam, evidence, proposal)
    check(verdict["afterSha256"] == pin["snapshot"]["afterSha256"] and
          not (verdict["newAlerts"] or verdict["remainingAlerts"]), "Candidate changed")
    return proposal


def verify(trial, case, seq, *, provider=None):
    files, root = trial.files, trial.root
    inventory, records = [], {}

    def measure(step):
        trial.transition(step)
        labels, count, inv = trial.probe(step)
        inventory.append([inv[k] for k in ("originalInventory", "controlInventory", "endpointIdentities",
                                           "controlConfig")] + [inv["policySnapshot"]["namespaceLabels"]])
        check(inventory[0] == inventory[-1], "Changed inventory")
        records[step["stage"]] = dict(labels=labels, attempts=count)
        return labels

    trial.preflight()
    measure(seq[0])
    measure(seq[1])
    try:
        fault = measure(seq[2])
        check(fault == files["static_labels"], "Fault not reproduced")
        source = root / "reference/synthetic"
        proposal = (provider or candidate)(files, case, read(source / "oam.json"), read(source / "evidence.json"))
        save(root / "proposal.json", proposal)
        text = yaml.safe_dump(proposal["after"], sort_keys=False)
        (root / "candidate.yaml").write_text(text, encoding="utf8")
        patched = yaml.safe_load(text)
        check(patched == proposal["after"], "Invalid YAML")
        items = files["after"]["items"]
        check(items.count(proposal["before"]) == 1, "Policy binding")
        files["patched"] = dict(files["after"], items=[patched if p == proposal["before"] else p for p in items])
        save(root / "patched.json", files["patched"])
        try:
            observed = measure(dict(seq[2], stage="patched", snapshot="patched"))
        finally:
            check(measure(dict(seq[2], stage="rollback")) == fault, "Rollback differs")
    finally:
        measure(seq[3])
    drift = {rid: v for rid, v in observed.items() if v != "match"}
    complete = observed.keys() == fault.keys()
    save(root / "verification.json", dict(stages=records, apiAccepted=True, afterSha256=proposal["afterSha256"],
         verifiedInTam=complete and not drift, drift=drift, humanReviewRequired=True))
    check(complete and not drift, "Post-patch mismatch")


if __name__ == "__main__":
    case, output, config = sys.argv[1:]
    check(case in CASES, case)
    root = Path(output)
    files, seq = prepare(case, root)
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    save(root / "run.json", dict(commit=sha, started=time.time(), config=CONFIG, case=case))
    verify(Trial(root, files, Path(config).resolve(strict=True)), case, seq)
