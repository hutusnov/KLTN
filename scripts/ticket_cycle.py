"""Offline cyclic two-policy experiment on the original Train Ticket TAM."""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

from scripts.compare_npguard_ticket import analyzer
from scripts.rq2_extended_pilot import ROOT, build_plan, check, digest, load, paired_edits, read


def cycle(names):
    names = sorted(names)
    check(len(names) == len(set(names)) >= 2, "Need distinct targets")
    return {a + "+" + b for a, b in zip(names, names[1:] + names[:1])}


def run(binary, out):
    app = "train-ticket"
    manifest, tam, _ = load(app, 1)
    folder = ROOT / "applications/train-ticket/generated"
    common = manifest["items"] + read(folder / "control-policies.json")["items"]
    policies = read(folder / "baseline.json")["items"]
    original = read(ROOT.parent / "docs/experiments/npguard-ticket.json")
    sha = hashlib.sha256(binary.read_bytes()).hexdigest()
    check(sha == original["binarySha256"] and digest(tam) == original["tamDigests"]["static"]
          and digest(policies) == original["baselineDigest"] and digest(common) == original["commonDigest"],
          "Inputs differ from single-policy experiment")
    wanted = cycle(p["metadata"]["name"] for p in policies)
    check(len(wanted) == 68 and len(tam["relations"]) == 216, "Unexpected fixture")
    out.mkdir()
    start = datetime.now(timezone.utc).isoformat()
    analyze = analyzer(binary, out, app, common, {"static": tam})
    check(not analyze("baseline", policies)["static"], "Baseline mismatch")
    rows = []
    for name, _, changed in paired_edits(policies):
        if name not in wanted:
            continue
        wanted.remove(name)
        plan = build_plan(tam, "change-aware", common + policies, common + changed, tam,
                          selection_rule="relation-endpoints-v1")
        selected = {app + "/" + r["relationId"] for r in plan["selectedRelations"]}
        key = digest(changed)
        drift = analyze(key, changed)["static"]
        rows.append(dict(targets=name, afterSha256=key, drift=drift, selected=sorted(selected),
                         omitted=sorted(drift.keys() - selected), fallback=plan["fallbackReason"]))
    check(not wanted and len({r["afterSha256"] for r in rows}) == 68, "Incomplete cycle")
    result = dict(start=start, end=datetime.now(timezone.utc).isoformat(), runtimeExecuted=False,
                  binarySha256=sha, tamDigest=digest(tam), baselineDigest=digest(policies),
                  commonDigest=digest(common), cases=rows)
    (out / "cycle.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")
    print(Counter(v for r in rows for v in r["drift"].values()))
    print(Counter(len(set(r["drift"].values())) for r in rows))
    print(sum(len(r["selected"]) for r in rows), sum(len(r["omitted"]) for r in rows))


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
