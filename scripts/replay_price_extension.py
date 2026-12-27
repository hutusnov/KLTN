"""Post-hoc development replay. No deployment or modification of historical proposals."""
from hashlib import sha256
from pathlib import Path
import json
import sys
from zipfile import ZipFile

from netpolguard.remediation.core import candidate, context, propose_rule, validate_proposal
from netpolguard.remediation.screen import declared_grants, review_scope
from scripts.rq3_ticket_scope import DOCS, SOURCE, check, classify, predict, read, replace, save, digest
from scripts.rq3_ticket_rules import target, resource_key
from scripts.ticket_projection import permission_delta
from scripts.ticket_wide_replay import HASHES, inputs


def extend(tam, oam, current, first):
    report, before, target_row = context(tam, oam, current, first)
    alerts = [r for r in report["relations"] if r["classification"] != "match"]
    check(2 <= len(alerts) <= 16 and all(r["classification"] == "under-permission"
          and r["destination"] == target_row["destination"] for r in alerts), "Expected one group")
    missing = sorted(r["relationId"] for r in alerts)
    original = declared_grants(tam, before, "allow")
    check(original.isdisjoint(missing), "Already granted")
    after = before
    for rid in missing:
        after = propose_rule(tam, oam, after, rid)["after"]
    check(declared_grants(tam, after, "allow") == original.union(missing)
          and not declared_grants(tam, after, "deny"), "Unexpected grant")
    return candidate(tam, oam, before, first, after, "rule-based",
                     "Preserve existing rules and append exact missing grants at one destination.")


def run(archives, binary, out):
    pin = read(DOCS / "ticket-projection.json")
    check(sha256(binary.read_bytes()).hexdigest() == pin["binarySha256"], "Binary mismatch")
    out.mkdir()
    full = read(SOURCE / "tam.json")
    records = []
    for order, expected in HASHES.items():
        path = archives / f"NetPolGuard-TrainTicket-verified-ticket-price-wide-{order}-50645625007-1.zip"
        check(sha256(path.read_bytes()).hexdigest() == expected, "Archive mismatch")
        files = inputs("price-wide")
        with ZipFile(path) as z:
            for k, obj in files.items():
                check(json.loads(z.read(f"trial/{k}.json")) == obj, k)
            oam = json.loads(z.read("trial/reference/synthetic/oam.json"))
        tam = files["tam"]
        before, changed = (files[k]["items"] for k in ("before", "after"))
        key = target(before, changed)
        old, = [x for x in changed if resource_key(x) == key]
        proposal = extend(tam, oam, old, "r003")
        _, new = validate_proposal(proposal, tam)
        check(not review_scope(tam, full, new)["additionalReviewRequired"], "Incomplete destination")
        save(out / (order + ".json"), proposal)
        records.append(dict(order=order, archive=expected, oam=digest(oam), patch=digest(new)))
    check(len({r["oam"] for r in records}) == 2 and len({r["patch"] for r in records}) == 1, "Replay")
    base = [o for name in ("app", "control-policies", "baseline") for o in read(SOURCE / (name+".json"))["items"]]
    clean, = [o for o in base if resource_key(o) == key]
    cache = {}
    baseline, alerts = predict(binary, out, cache, full, base)
    check(not alerts and baseline == pin["fullBaseline"], "Baseline")
    pre, left = predict(binary, out, cache, full, replace(base, clean, old))
    post, right = predict(binary, out, cache, full, replace(base, clean, new))
    tables = [read(out / k / "connections.json") for k in (baseline, pre, post)]
    delta = classify(*tables)
    save(out / "delta.json", delta)
    coverage = dict(before=permission_delta(full, tables[0], tables[1], left),
                    after=permission_delta(full, tables[0], tables[2], right))
    save(out / "summary.json", dict(runtimeExecuted=False, sourceRun=50645625007, trials=records,
         measured=len(tam["relations"]), modeled=len(full["relations"]), binary=pin["binarySha256"],
         coverage=coverage, baseline=baseline, predictedBefore=left, predictedAfter=right, policy=new,
         permissionCounts={k:len(v) for k,v in delta.items()}))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
