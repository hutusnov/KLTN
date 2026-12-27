"""Replay rule proposals on small round-one full OAMs. No cluster writes."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

import yaml

from netpolguard.remediation.core import digest, propose_rule, validate_proposal
from scripts.audit_remediation_history import drift
from scripts.compare_npguard import project
from scripts.prepare_s2 import prepare, read, resource_key, check, save
from scripts.s2_matched_round import slots
from scripts.summarize_s2 import collect


def propose(tam, oam, docs, key, alerts):
    check(drift(tam, oam) == alerts, "Observed alerts changed")
    if not alerts:
        return "control", None
    check(len(alerts) == 1, "Expected one target")
    policies = [p for p in docs if resource_key(p) == key]
    if not policies:
        return "absent-policy", None
    policy, = policies
    try:
        proposal = propose_rule(tam, oam, policy, next(iter(alerts)))
    except ValueError as exc:
        reasons = {"Broad or unsupported rule": "unsupported-rule",
                   "Destination selector must exactly match the declared workload selector": "selector-mismatch"}
        if str(exc) not in reasons:
            raise
        return reasons[str(exc)], None
    before, candidate = validate_proposal(proposal, tam)
    check(before == policy and resource_key(candidate) == key and proposal["oamSha256"] == digest(oam),
          "Proposal input mismatch")
    return "proposed", proposal


def analyze(binary, folder, docs, inputs):
    folder.mkdir()
    (folder / "input.yaml").write_text(yaml.safe_dump_all(docs, sort_keys=False), encoding="utf8")
    result = subprocess.run([binary, "list", "--dirpath", str(folder), "-o", "json"],
                            capture_output=True, timeout=90)
    (folder / "connections.json").write_bytes(result.stdout)
    (folder / "diagnostic.log").write_bytes(result.stderr)
    result.check_returncode()
    check(not result.stderr.strip(), "Review NP-Guard diagnostics")
    return project(inputs, json.loads(result.stdout))


def changed_connections(baseline, patched):
    def index(items):
        table = {(r["src"], r["dst"]): r["conn"] for r in items}
        check(len(table) == len(items), "Duplicate connection")
        return table

    old, new = index(baseline), index(patched)
    return [dict(src=k[0], dst=k[1], baseline=old.get(k), patched=new.get(k))
            for k in sorted(old.keys() | new.keys()) if old.get(k) != new.get(k)]


def run(root, binary, dest):
    plan = prepare("small")
    pairs = slots(collect(plan, [root])["pairs"])
    dest.mkdir()
    report = dict(profile="small", round=1, runtimePatchVerified=False, modelExecuted=False,
                  targetPolicyKnown=True, excluded=["teastore/r008"],
                  binarySha256=hashlib.sha256(binary.read_bytes()).hexdigest(), cases=[])
    check(not analyze(binary, dest / "baseline", plan["before"], plan["inputs"]), "Baseline drift")
    baseline = read(dest / "baseline/connections.json")
    for index, pair in sorted(pairs.items()):
        c = plan["cases"][pair["key"]]
        app = c["app"]
        src = root / f"case{index:02d}"
        out = dest / src.name
        out.mkdir()
        docs = read(src / "after.json")
        check(docs == c["after"], "Configuration mismatch")
        tam = plan["inputs"][app]["tam"]
        oam = read(src / "full-matrix" / app / "oam.json")
        alerts = pair["referenceDrift"]
        check(all(k.startswith(app + "/") for k in alerts), "Unexpected application")
        status, proposal = propose(tam, oam, docs, c["resource"],
                                   {k.split("/")[1]: v for k, v in alerts.items()})
        row = dict(case=pair["key"], observed=alerts, status=status, oamSha256=digest(oam))
        check(analyze(binary, out / "before", docs, plan["inputs"]) == alerts, "Static input differs")
        if proposal:
            save(out / "proposal.json", proposal)
            _, candidate = validate_proposal(proposal, tam)
            patched = [candidate if resource_key(x) == c["resource"] else x for x in docs]
            remaining = analyze(binary, out / "after", patched, plan["inputs"])
            differences = changed_connections(baseline, read(out / "after/connections.json"))
            save(out / "differences.json", differences)
            row.update(changedWorkloadPairs=len(differences), afterSha256=digest(candidate), staticAfter=remaining,
                       newAlerts=sorted(remaining.keys() - alerts.keys()))
        report["cases"].append(row)
    save(dest / "report.json", report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("root", "binary", "dest"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    run(args.root, args.binary.resolve(strict=True), args.dest)
