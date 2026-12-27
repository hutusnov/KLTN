"""Audit a six-stage Ledger rule trial from raw measurements, without cluster access."""
from pathlib import Path
import sys
import yaml

from scripts.audit_s2_pair import measure
from scripts.ledger_holdout import freeze, generate
from scripts.ledger_rules import replacement
from scripts.run_ledger import CONFIG, ROOT, check, read, save, steps
from scripts.s2_endpoint_identity import endpoints
from scripts.verify_ledger_rule import candidate

ORDER = ("open", "baseline", "reference", "patched", "rollback", "restore")


def score(records, fault, sha):
    check(tuple(records) == ORDER, "Stage order")
    clean = dict.fromkeys(fault, "match")
    for stage in ORDER:
        row = records[stage]
        check(row["attempts"] == len(fault) and row["labels"].keys() == fault.keys(), "Coverage")
        if stage != "patched":
            check(row["labels"] == (fault if stage in ("reference", "rollback") else clean), stage)
    drift = {k: v for k,v in records["patched"]["labels"].items() if v != "match"}
    return dict(stages=records, apiAccepted=True, afterSha256=sha, verifiedInTam=not drift,
                drift=drift, humanReviewRequired=True)


def audit(root, case, commit, *, provider=None):
    files = dict(generate())[case]
    check(freeze() == read(ROOT/"research-design/ledger-holdout.json"), "Changed fixture")
    return audit_files(root, case, commit, files, provider)


def audit_files(root, case, commit, files, provider):
    for name, data in files.items():
        check(read(root/(name+".json")) == data, name)
    run = read(root/"run.json")
    check(run["case"] == case and run["commit"] == commit and run["config"] == CONFIG, "Provenance")
    seq = [s for s in steps(files) if s["stage"] != "selected"]
    check(read(root/"sequence.json") == seq, "Base plan")
    src = root/"reference/synthetic"
    proposal = (provider or candidate)(files, case, read(src/"oam.json"), read(src/"evidence.json"))
    check(proposal == read(root/"proposal.json") and
          yaml.safe_load((root/"candidate.yaml").read_bytes()) == proposal["after"], "Proposal binding")
    files["patched"] = dict(files["after"], items=replacement(files["after"]["items"], proposal))
    check(files["patched"] == read(root/"patched.json"), "Other changes")
    seq[3:3] = [dict(seq[2], stage="patched", snapshot="patched"), dict(seq[2], stage="rollback")]
    inventory, ids, records = [], [], {}
    previous = run["started"]
    for step in seq:
        stage = step["stage"]
        folder = root/stage/"synthetic"
        timing = read(folder.parent/"synthetic.time.json")
        evidence = read(folder/"evidence.json")
        previous = advance(previous, ids, timing, evidence["runId"])
        labels, count, inv = measure(folder, files[step["tam"]], step["plan"], files[step["snapshot"]]["items"])
        check(inv["controlConfig"] == files["controls"], "Changed controls")
        inventory.append((inv["originalInventory"], inv["controlInventory"], endpoints(evidence),
                          inv["policySnapshot"]["namespaceLabels"]))
        check(inventory[-1] == inventory[0], "Inventory changed")
        records[stage] = dict(labels=labels, attempts=count)
    result = score(records, files["static_labels"], proposal["afterSha256"])
    check(read(root/"verification.json") == result, "Verification summary mismatch")
    return dict(case=case, commit=commit, runIds=ids, verification=result)


def advance(previous, ids, timing, uid):
    check(previous <= timing["start"] < timing["end"], "Stage chronology")
    check(isinstance(uid, str) and uid and uid not in ids, "Repeated or missing run")
    ids.append(uid)
    return timing["end"]


if __name__ == "__main__":
    source, case, revision, dest = sys.argv[1:]
    save(Path(dest), audit(Path(source), case, revision))
