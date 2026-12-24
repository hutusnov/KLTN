"""Development-only rule replay on observed Train Ticket service slices."""
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from netpolguard.remediation.core import propose_group
from scripts.audit_remediation_history import drift
from scripts.rq3_rule_replay import (analyze, changed_connections, check, digest, propose,
                                    read, resource_key, save, validate_proposal)
from scripts.ticket_archive_index import FIRST, DIGEST, DOCS, initial, unpack


def target(before, after):
    def index(items):
        keys = {resource_key(p): p for p in items if p["kind"] == "NetworkPolicy"}
        check(len(keys) == sum(p["kind"] == "NetworkPolicy" for p in items), "Duplicate policy")
        return keys
    a, b = index(before), index(after)
    keys = [k for k in a.keys() | b.keys() if a.get(k) != b.get(k)]
    check(len(keys) == 1, "Expected one edited policy")
    return keys[0]


def replay(root, binary, dest):
    archive = initial.replay(root)
    check(archive == read(DOCS / "ticket-coverage.json"), "Archive replay changed")
    results = []
    for (_, case, order, folder), trial in zip(initial.trials(), archive["trials"], strict=True):
        src = root / folder / "trial"
        out = dest / folder
        out.mkdir()
        tam = read(src / "tam.json")
        oam = read(src / "reference/synthetic/oam.json")
        before, after = [read(src / (k + ".json"))["items"] for k in ("before", "after")]
        key = target(before, after)
        alerts = trial["drift"]
        if len(alerts) > 1:
            check(drift(tam, oam) == alerts and set(alerts.values()) == {"under-permission"}, "Group")
            current, = [x for x in after if resource_key(x) == key]
            try:
                proposal = propose_group(tam, oam, current, min(alerts))
            except ValueError as exc:
                if (str(exc) != "Grouped repair requires 2..16 alerts and an empty ingress policy"
                        or not current["spec"].get("ingress")):
                    raise
                status, proposal = "unsupported-nonempty-group", None
            else:
                prior, _ = validate_proposal(proposal, tam)
                check(prior == current and proposal["oamSha256"] == digest(oam), "Group input")
                status = "group-proposed"
        else:
            status, proposal = propose(tam, oam, after, key, alerts)
        record = dict(case=case, first=order, run=folder, tamSha256=digest(tam), oamSha256=digest(oam),
                      policy=key, observed=alerts, status=status, relations=len(tam["relations"]))
        inputs = {"train-ticket": {"tam": tam}}
        check(not analyze(binary, out / "baseline", before, inputs), "Baseline")
        expected = {"train-ticket/" + k: v for k, v in alerts.items()}
        check(analyze(binary, out / "mutation", after, inputs) == expected, "Mutation mismatch")
        if proposal:
            save(out / "proposal.json", proposal)
            _, candidate = validate_proposal(proposal, tam)
            patched = [candidate if resource_key(x) == key else x for x in after]
            remaining = analyze(binary, out / "candidate", patched, inputs)
            delta = changed_connections(read(out / "baseline/connections.json"),
                                        read(out / "candidate/connections.json"))
            mutation_delta = changed_connections(read(out / "baseline/connections.json"),
                                                 read(out / "mutation/connections.json"))
            record["remainingDifferences"] = [d for d in delta if d in mutation_delta]
            record["otherDifferences"] = [d for d in delta if d not in mutation_delta]
            save(out / "differences.json", delta)
            record.update(candidateSha256=digest(candidate), predictedAfter=remaining,
                          differentWorkloadPairs=len(delta), newAlerts=sorted(remaining.keys()-expected.keys()))
        results.append(record)
    return results


def run(archives, binary, dest):
    binary_hash = sha256(binary.read_bytes()).hexdigest()
    check(binary_hash == read(DOCS / "npguard-ticket.json")["binarySha256"], "Binary mismatch")
    dest.mkdir()
    now = datetime.now(timezone.utc).isoformat()
    with TemporaryDirectory() as tmp:
        unpack(archives / FIRST, Path(tmp), DIGEST)
        rows = replay(Path(tmp), binary.resolve(), dest)
    save(dest / "report.json", dict(start=now, archive=FIRST, archiveSha256=DIGEST,
         binarySha256=binary_hash, runtimeExecuted=False, evaluationEligible=False, trials=rows))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
