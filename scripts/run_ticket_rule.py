"""Verify pinned rule candidates on isolated Train Ticket slices using fresh full observations."""
from pathlib import Path
import subprocess
import sys
import time

import yaml

from scripts.run_ticket_slice import CONFIG, TicketTrial, check, inputs, read, save, steps
from scripts.ticket_rule_replay import DOCS, replace, replacement

CASES = ("config", "station", "peer-mismatch", "extra-peer")


def price_extension(files, oam, drift):
    from scripts.replay_price_extension import extend, target, resource_key, validate_proposal
    from scripts.audit_remediation_history import drift as observed
    pin = read(DOCS / "rq3-price-extension.json")
    tam = files["tam"]
    check(len(tam["relations"]) == pin["measured"] == 17, "Expected wide price TAM")
    check(observed(tam, oam) == drift == pin["predictedBefore"] ==
          dict.fromkeys(("r003", "r014"), "under-permission"), "Wrong price faults")
    changed = files["after"]["items"]
    key = target(files["before"]["items"], changed)
    old, = [x for x in changed if resource_key(x) == key]
    proposal = extend(tam, oam, old, "r003")
    _, policy = validate_proposal(proposal, tam)
    check(policy == pin["policy"] and {r["patch"] for r in pin["trials"]} == {proposal["afterSha256"]},
          "Unrecognized grouped proposal")
    return proposal


def prepare_patch(files, root, case):
    report = read(root / "reference/synthetic/report.json")
    drift = {r["relationId"]: r["classification"] for r in report["relations"]
             if r["classification"] != "match"}
    check(report["orchestration"]["exitCode"] == 1, "Expected drift")
    oam = read(root / "reference/synthetic/oam.json")
    if case == "price-wide":
        proposal = price_extension(files, oam, drift)
    else:
        check(len(drift) == 1, "Expected one fault")
        proposal = replacement(files, oam, drift)
        frozen = [r for r in read(DOCS / "ticket-rule-replay.json")["cases"] if r["case"] == case]
        check(frozen and all(r["patchSha256"] == proposal["afterSha256"] and r["observed"] == drift
                             for r in frozen), "Unrecognized rule proposal")
    files["patched"] = dict(files["after"], items=replace(files["after"]["items"],
                                                           proposal["before"], proposal["after"]))
    return proposal


def same_inventory(a, b):
    # Reapplying a policy changes its resourceVersion. measure() checks every policy spec.
    return all(a[k] == b[k] for k in ("originalInventory", "controlInventory", "controlConfig")) and (
        a["policySnapshot"]["namespaceLabels"] == b["policySnapshot"]["namespaceLabels"])


class RuleTrial(TicketTrial):
    def execute_case(self, case):
        seq = list(steps(self.files))
        self.preflight()
        for stage in seq[:2]:
            self.transition(stage)
            self.probe(stage)
        try:
            self.transition(seq[2])
            fault, _, original = self.probe(seq[2])
            check(fault == self.files["static_labels"], "Unexpected fault")
            proposal = prepare_patch(self.files, self.root, case)
            save(self.root / "proposal.json", proposal)
            with (self.root / "candidate.yaml").open("x", encoding="utf8") as stream:
                yaml.safe_dump(proposal["after"], stream, sort_keys=False)
            try:
                patch = dict(seq[2], stage="patch", snapshot="patched")
                self.transition(patch)
                labels, _, inv = self.probe(patch)
                check(labels == dict.fromkeys(fault, "match"), "Unresolved or new drift")
                check(same_inventory(inv, original), "Pod turnover")
            finally:
                rollback = dict(seq[2], stage="rollback")
                self.transition(rollback)
                labels, _, inv = self.probe(rollback)
                check(fault == labels and same_inventory(inv, original), "Rollback differs")
        finally:
            self.transition(seq[4])
            self.probe(seq[4])


if __name__ == "__main__":
    case, output, config = sys.argv[1:]
    check(case in (*CASES, "price-wide"), case)
    root = Path(output)
    root.mkdir()
    files = inputs(case)
    for key, value in files.items():
        save(root / (key + ".json"), value)
    save(root / "run.json", dict(commit=subprocess.check_output(["git", "rev-parse", "HEAD"],
         text=True).strip(), case=case, started=time.time(), config=CONFIG))
    RuleTrial(root, files, Path(config).resolve(strict=True)).execute_case(case)
