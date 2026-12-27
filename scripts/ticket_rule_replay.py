"""Offline deterministic proposals from replayed Train Ticket full observations."""
import sys
from hashlib import sha256
from pathlib import Path

import yaml

from netpolguard.remediation.core import propose_rule, validate_proposal
from netpolguard.remediation.screen import lost_declared_grants, unwanted_declared_grants
from scripts.audit_ticket_slice import WEB, audit, inputs, read, save, check
from scripts.rq3_rule_delta import classify
from scripts.ticket_projection import DOCS, SOURCE, predict


def replacement(files, oam, drift):
    if not drift:
        return None
    target, = drift
    current, = [b for a, b in zip(files["before"]["items"], files["after"]["items"], strict=True)
                if a != b and b["kind"] == "NetworkPolicy"]
    tam = files["tam"]
    proposal = propose_rule(tam, oam, current, target)
    old, patch = validate_proposal(proposal, tam)
    check(old == current and proposal["targetClassification"] == drift[target], "Wrong target")
    check(not lost_declared_grants(tam, old, patch) and not unwanted_declared_grants(tam, patch),
          "Grant preservation failed")
    return proposal


def replace(objects, old, new):
    check(objects.count(old) == 1 and old["metadata"] == new["metadata"], "Ambiguous replacement")
    return [new if obj == old else obj for obj in objects]


def run(binary, out, folders):
    reference = read(DOCS / "ticket-projection.json")
    check(sha256(binary.read_bytes()).hexdigest() == reference["binarySha256"], "Binary mismatch")
    out.mkdir()
    full = read(SOURCE / "tam.json")
    base = [o for name in ("app", "control-policies", "baseline")
            for o in read(SOURCE / (name + ".json"))["items"]]
    cache, patches, rows = {}, {}, []
    baseline, initial = predict(binary, out, cache, full, base)
    check(not initial and baseline == reference["fullBaseline"], "Baseline mismatch")
    for case, root, ref in zip(["config", "station", *WEB, *WEB], folders, reference["cases"], strict=True):
        run = audit(root, case)
        drift = run["comparison"]["referenceDrift"]
        first = run.get("first", "reference")
        check((case, run["commit"], first, drift) == (ref["case"], ref["commit"], ref["first"], ref["observed"]),
              "Source trial mismatch")
        files = inputs(case)
        proposal = replacement(files, read(root / "reference/synthetic/oam.json"), drift)
        row = dict(case=case, first=first, observed=drift, proposed=proposal is not None)
        rows.append(row)
        if proposal is None:
            continue
        old, new = proposal["before"], proposal["after"]
        check(patches.setdefault(case, new) == new, "Inconsistent patch")
        name = case + "-" + first
        save(out / (name + ".json"), proposal)
        (out / (name + ".yaml")).write_text(yaml.safe_dump(new, sort_keys=False), encoding="utf8")
        check(yaml.safe_load((out / (name + ".yaml")).read_text(encoding="utf8")) == new, "Invalid YAML")
        clean, = [obj for obj in base if obj["kind"] == old["kind"] and obj["metadata"] == old["metadata"]]
        changed = replace(base, clean, old)
        before, predicted = predict(binary, out, cache, full, changed)
        check(before == ref["fullAfter"] and predicted == drift, "Wrong full policy snapshot")
        small_key, small_alerts = predict(binary, out, cache, files["tam"],
                                          replace(files["after"]["items"], old, new))
        after, alerts = predict(binary, out, cache, full, replace(changed, old, new))
        delta = classify(*(read(out / key / "connections.json") for key in (baseline, before, after)))
        row.update(oamSha256=proposal["oamSha256"], patchSha256=proposal["afterSha256"],
                   identicalToBaseline=new == clean, sliceAfter=small_key, fullAfter=after,
                   sliceAlerts=small_alerts, fullAlerts=alerts, counts={k: len(v) for k, v in delta.items()})
        save(out / (name + "-delta.json"), delta)
    save(out / "summary.json", dict(modelExecuted=False, patchRuntimeVerified=False,
         binarySha256=reference["binarySha256"], distinctFaultCases=len(patches), cases=rows))


if __name__ == "__main__":
    binary, out, *roots = map(Path, sys.argv[1:])
    run(binary.resolve(), out, roots)
