"""Bind an exploratory paired block to the previously published 16-target corpus."""
import csv

from netpolguard.mutations.corpus import digest, resource_key
from scripts.prepare_s2 import ROOT, FULL, S2, check, finalize
from scripts.rq2_extended_pilot import edits


def extended(profile, base):
    with (ROOT.parent / "docs/experiments/rq2-pilot.csv").open(encoding="utf8") as stream:
        rows = [r for r in csv.DictReader(stream) if r["profile"] == base["profile"]]
    frozen = {(r["target"], r["mutation"]): r for r in rows}
    check(len(frozen) == len(rows) == 48, "Incomplete extended corpus")
    cases, schedule, expected = {}, [], {}
    inputs = base["inputs"]
    for app, data in inputs.items():
        policies = data["baseline"]["items"]
        for target, mode, changed in edits(policies):
            row = frozen.pop((target, mode))
            combined = [p for a, d in inputs.items()
                        for p in (changed if a == app else d["baseline"]["items"])]
            check(digest(combined) == row["afterSha256"], target)
            resource, = [resource_key(p) for p in policies if p["metadata"]["name"] == target]
            key = f"{app}/{target}/{mode}"
            expected[key] = row
            cases[key] = dict(app=app, resource=resource, changed=changed)
    check(not frozen and len(cases) == 48, "Unexpected target set")
    # Alternate strategy order within each application and mutation category.
    for index, key in enumerate(sorted(cases)):
        order = [FULL, S2] if index % 2 == 0 else [S2, FULL]
        schedule.append(dict(round=1, index=index, key=key, order=order))
    plan = finalize(profile, base["before"], inputs, cases, schedule)
    for key, case in cases.items():
        row = expected[key]
        picked = sorted(f"{a}/{rid}" for a, ids in case["selected"].items() for rid in ids)
        check(picked == row["selected"].split() and not case["fallback"], key)
        check(case["plannedAttempts"] == {FULL: int(row["full"]), S2: int(row["relation"])}, key)
    return plan
