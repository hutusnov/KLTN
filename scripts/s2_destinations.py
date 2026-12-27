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


def diagnostics(plan, pairs):
    """Static predictions are provisional and never replace the runtime reference."""
    from scripts.coverage_s2_small import diagnostic
    from scripts.rq2_extended_pilot import generate

    profile = plan["profile"].removeprefix("extended-")
    modeled = {(r["target"], r["mutation"]): r for r in generate(profile)}
    with (ROOT.parent / "docs/experiments/rq2-pilot.csv").open(encoding="utf8") as stream:
        frozen = {(r["target"], r["mutation"]): r["modeledDrift"]
                  for r in csv.DictReader(stream) if r["profile"] == profile}
    check(len(modeled) == 48 and {k: r["modeledDrift"] for k, r in modeled.items()} == frozen,
          "Static predictions changed")
    intent = {app + "/" + r["id"]: r["expected"] for app, data in plan["inputs"].items()
              for r in data["tam"]["relations"]}
    comparisons = {}
    for pair in pairs:
        key = pair["key"]
        app, target, mode = key.split("/")
        case = plan["cases"][key]
        row = modeled[target, mode]
        check(key not in comparisons and app == case["app"], key)
        by_key = {resource_key(p): p for p in case["after"] if p["kind"] == "NetworkPolicy"}
        policies = [by_key[resource_key(p)] for data in plan["inputs"].values()
                    for p in data["baseline"]["items"]]
        check(digest(policies) == row["afterSha256"], key)
        affected = set(row["modeledDrift"].split())
        check(affected <= intent.keys() and set(pair["untested"]) == intent.keys() - set(row["selected"].split()),
              "Unexpected relation scope")
        expected = dict.fromkeys(intent, "match")
        for rid in sorted(affected):
            expected[rid] = "under-permission" if intent[rid] == "allow" else "over-permission"
        comparisons[key] = dict(predictedDrift={k: v for k, v in expected.items() if v != "match"},
                                **diagnostic(expected, pair))
    return dict(mainEvaluationEligible=False, source="static-model", comparisons=comparisons)
