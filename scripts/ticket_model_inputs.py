"""Build and screen same-input Train Ticket requests without applying any policy."""
import argparse
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

from netpolguard.remediation.core import candidate, digest, model_request
from netpolguard.remediation.local import generate
from netpolguard.remediation.snapshot import assess as snapshot_check
from scripts.audit_local_pilot import modeled_drift, screen
from scripts.audit_ticket_rule import CASES, audit, check, read, save
from scripts.ticket_rule_replay import DOCS, inputs, predict, replace


def assess(args, evidence, answer):
    tam, oam, before, target = args
    check(modeled_drift(tam, evidence, before, before) == [target], "Cannot reproduce initial drift")
    result = screen(*args, answer, evidence)
    alerts = result.get("modeledDrift", [])
    return dict(**result, eligibleForLab=result["stage"] == "prepared" and result.get("modeledDrift") == [],
                unresolved=target in alerts, newAlerts=sorted(set(alerts) - {target}),
                runtimeVerified=False, humanReviewRequired=True)


def prepare(root, dest):
    frozen = read(DOCS / "ticket-rule-runtime.json")["cases"]
    rows, jobs = [], []
    for case, source in zip(CASES, frozen, strict=True):
        trial = root / case / "trial"
        check(audit(trial, case) == source, case)
        before = read(trial / "proposal.json")
        evidence = read(trial / "reference/synthetic/evidence.json")
        args = (read(trial / "tam.json"), read(trial / "reference/synthetic/oam.json"),
                before["before"], before["targetRelationId"])
        request = model_request(*args)
        for key in ("tamSha256", "oamSha256"):
            check(request[key] == before[key], key)
        check(request["currentPolicy"] == args[2] and request["target"]["relationId"] == args[3], case)
        answer = dict(explanation="Rule comparison", policy=before["after"])
        rule = assess(args, evidence, answer)
        check(rule["eligibleForLab"], "Reference rejected")
        negative = deepcopy(args[2])
        negative["spec"]["ingress"] = []
        control = assess(args, evidence, dict(explanation="Negative control", policy=negative))
        rejected = candidate(*args, negative, "rule-based", "Constructed negative control")
        for proposal, expected in ((before, rule), (rejected, control)):
            verdict = snapshot_check(args[0], args[1], evidence, proposal)
            check((verdict["status"] == "prepared-unverified") == expected["eligibleForLab"]
                  and verdict["newAlerts"] == expected["newAlerts"]
                  and verdict["unresolved"] == expected["unresolved"], "Snapshot check mismatch")
        rows.append(dict(case=case, requestSha256=digest(request), inputOam=source["oamSha256"],
                         target=args[3], rule=rule, emptyIngress=control))
        jobs.append((case, request, args, evidence))
    dest.mkdir()
    for case, request, _, _ in jobs:
        save(dest / (case + ".json"), request)
    save(dest / "checks.json", dict(cases=rows, modelExecuted=False, runtimeExecuted=False))
    return jobs


def crosscheck(binary, dest):
    binary = binary.resolve()
    sha = sha256(binary.read_bytes()).hexdigest()
    check(sha == read(DOCS / "npguard-ticket.json")["binarySha256"], "Binary mismatch")
    cache, rows = {}, []
    for row in read(dest / "checks.json")["cases"]:
        case = row["case"]
        files = inputs(case)
        old = read(dest / (case + ".json"))["currentPolicy"]
        negative = deepcopy(old)
        negative["spec"]["ingress"] = []
        objects = replace(files["after"]["items"], old, negative)
        key, alerts = predict(binary, dest, cache, files["tam"], objects)
        check(sorted(alerts) == sorted(row["emptyIngress"]["modeledDrift"]), case)
        rows.append(dict(case=case, snapshot=key, alerts=alerts))
    save(dest / "negative-controls.json", dict(binarySha256=sha, cases=rows))


def infer(root, dest, endpoint):
    jobs = prepare(root, dest)
    check(read(dest / "checks.json") == read(DOCS / "ticket-model-checks.json"), "Input set changed")
    results = []
    for case, request, args, evidence in jobs:
        folder = dest / case
        result = generate(*args, "qwen3:4b", endpoint, folder, context_tokens=8192)
        row = dict(case=case, generation=result)
        if result["status"] == "prepared-unverified":
            check(read(folder / "request.json") == request, "Unexpected model input")
            proposal = read(folder / "proposal.json")
            check(proposal["before"] == args[2] and proposal["targetRelationId"] == args[3], case)
            row["snapshot"] = snapshot_check(args[0], args[1], evidence, proposal)
            policy = proposal["after"]
            row["screen"] = assess(args, evidence, dict(explanation=proposal["explanation"], policy=policy))
        results.append(row)
        save(folder / "assessment.json", row)
        if not result["modelInvoked"]:
            break
    save(dest / "local-results.json", dict(runtimeExecuted=False, cases=results))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--infer-local", action="store_true")
    parser.add_argument("--endpoint", default="http://127.0.0.1:11439")
    parser.add_argument("--npguard", type=Path)
    opts = parser.parse_args()
    if opts.infer_local:
        infer(opts.root, opts.dest, opts.endpoint)
    else:
        prepare(opts.root, opts.dest)
    if opts.npguard:
        crosscheck(opts.npguard, opts.dest)
