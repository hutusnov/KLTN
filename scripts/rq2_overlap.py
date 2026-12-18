"""Offline check for jointly necessary edits on overlapping ingress grants."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

from scripts.compare_npguard_ticket import analyzer
from scripts.rq2_extended_pilot import ROOT, build_plan, check, digest, load, read


TARGETS = {"teastore": "app-teastore-registry", "online-boutique": "app-currencyservice",
           "train-ticket": "app-ts-station-service"}


def snapshots(policies, target):
    primary, = [p for p in policies if p["metadata"]["name"] == target]
    check(primary["spec"]["ingress"], "Need existing grant")
    duplicate = deepcopy(primary)
    duplicate["metadata"]["name"] = "npg-overlap"
    check(all(p["metadata"]["name"] != "npg-overlap" for p in policies), "Name collision")
    base = policies + [duplicate]
    for mode in ("baseline", "first", "second", "both"):
        changed = deepcopy(base)
        for p in changed:
            name = p["metadata"]["name"]
            if ((name == target and mode in ("first", "both"))
                    or (name == "npg-overlap" and mode in ("second", "both"))):
                p["spec"]["ingress"] = []
        yield mode, changed


def experiment(binary, out, app, target):
    folder = ROOT / ("applications/train-ticket/generated" if app == "train-ticket"
                     else "extended-candidates-v2/" + app)
    manifest, tam, _ = load(app, 2 if app == "teastore" else 1)
    common = manifest["items"] + read(folder / "control-policies.json")["items"]
    policies = read(folder / "baseline.json")["items"]
    variants = dict(snapshots(policies, target))
    before = common + variants["baseline"]
    out.mkdir()
    analyze = analyzer(binary, out, app, common, {"original": tam})
    check(not analyze("original", policies)["original"], "Original mismatch")
    rows = {}
    for mode, items in variants.items():
        drift = analyze(mode, items)["original"]
        if mode == "baseline":
            check(not drift, "Duplicated baseline mismatch")
        plan = build_plan(tam, "change-aware", before, common + items, tam,
                          selection_rule="relation-endpoints-v1")
        selected = sorted(app + "/" + r["relationId"] for r in plan["selectedRelations"])
        rows[mode] = dict(afterSha256=digest(items), selected=selected, drift=drift,
                          omitted=sorted(drift.keys() - set(selected)), fallback=plan["fallbackReason"])
    excluded = [r["id"] for r in tam["relations"] if r["source"] == r["destination"]]
    return dict(target=target, tamDigest=digest(tam), commonDigest=digest(common),
                policiesDigest=digest(policies), excludedSelf=excluded, total=len(tam["relations"]), cases=rows)


if __name__ == "__main__":
    binary, dest = map(Path, sys.argv[1:])
    sha = hashlib.sha256(binary.read_bytes()).hexdigest()
    check(sha == read(ROOT.parent / "docs/experiments/npguard-ticket.json")["binarySha256"], "Binary")
    dest.mkdir()
    data = dict(runtimeExecuted=False, binarySha256=sha, started=datetime.now(timezone.utc).isoformat(),
                apps={app: experiment(binary, dest / app, app, target) for app, target in TARGETS.items()},
                finished=datetime.now(timezone.utc).isoformat())
    (dest / "overlap.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf8")
