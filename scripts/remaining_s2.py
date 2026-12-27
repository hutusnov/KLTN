"""Rebuild outstanding S2 slots from separately audited evidence, without pooling timings."""
import argparse
import csv
from pathlib import Path

from scripts.prepare_s2 import FULL, S2, SIZES, check, digest, export, prepare, save, read
from scripts.summarize_s2 import collect


def remaining(plan, batches):
    profile = plan["profile"]
    schedule = {(r["round"], r["index"]): r for r in plan["schedule"]}
    check(len(schedule) == len(plan["schedule"]), "Duplicate scheduled slot")
    seen = set()
    for batch in batches:
        check(batch["profile"] == profile, "Wrong profile")
        for pair in batch["pairs"]:
            slot = pair["round"], pair["index"]
            row = schedule.get(slot)
            check(row and pair["key"] == row["key"] and pair["order"] == row["order"], "Wrong trial")
            check(slot not in seen, "Repeated trial across batches")
            seen.add(slot)
    for slot, row in schedule.items():
        if slot in seen:
            continue
        case = plan["cases"][row["key"]]
        yield dict(profile=profile, round=row["round"], index=row["index"], case=row["key"],
                   first=row["order"][0], fullPlanned=case["plannedAttempts"][FULL],
                   s2Planned=case["plannedAttempts"][S2], afterDigest=digest(case["after"]))


def detection_counts(pairs):
    """Count relation observations separately from trial slots and distinct cases."""
    directions = ("under-permission", "over-permission")
    full = dict.fromkeys(directions, 0)
    selected = dict.fromkeys(directions, 0)
    hits = dict.fromkeys(directions, 0)
    controls = discrepancies = reference_alerts = selected_alerts = 0
    slots = set()
    for pair in pairs:
        slot = (pair["round"], pair["index"])
        check(slot not in slots, "Repeated trial")
        slots.add(slot)
        ref, obs = pair["referenceDrift"], pair["selectedDrift"]
        for drift, counts in ((ref, full), (obs, selected)):
            for value in drift.values():
                check(value in counts, "Unknown direction")
                counts[value] += 1
        for key, direction in ref.items():
            hits[direction] += obs.get(key) == direction
        discrepancies += ref != obs
        if pair["key"].endswith("/equivalent-peer"):
            controls += 1
            reference_alerts += bool(ref)
            selected_alerts += bool(obs)
    return dict(slots=len(slots), distinctCases=len({p["key"] for p in pairs}),
                controlSlots=controls, controlAlerts={FULL: reference_alerts, S2: selected_alerts},
                relationDrifts={FULL: full, S2: selected}, sameDirectionHits=hits,
                differingSlots=discrepancies)


def build(dest, groups, interrupted, recovered=()):
    roots = [p.resolve(strict=True) for _, *paths in groups for p in map(Path, paths)]
    check(len(set(roots)) == len(roots), "Repeated block")
    interrupted = {p.resolve(strict=True) for p in interrupted}
    check(interrupted.issubset(roots), "Unknown interrupted block")
    check(all(g[0] in SIZES and len(g) >= 2 for g in groups), "Expected profile and block directories")
    recovered = {p.resolve(strict=True) for p in recovered}
    medium = {Path(p).resolve() for kind, *paths in groups if kind == "medium" for p in paths}
    check(recovered.issubset(medium) and not recovered.intersection(interrupted),
          "Expected a separate medium recovery block")
    dest.mkdir()
    summary = {"runtimeExecuted": False, "profiles": {}}
    rows = []
    for profile in SIZES:
        plan = prepare(profile)
        frozen = export(plan, dest / profile)
        batches = []
        for kind, *paths in groups:
            if kind != profile:
                continue
            folders = [Path(path).resolve(strict=True) for path in paths]
            for folder in folders:
                check(read(folder / "schedule.json") == frozen, "Frozen schedule mismatch")
            batches.append(collect(plan, folders, interrupted=interrupted.intersection(folders),
                                   recovered=recovered.intersection(folders)))
        pending = list(remaining(plan, batches))
        rows.extend(pending)
        summary["profiles"][profile] = dict(
            detection=detection_counts([p for b in batches for p in b["pairs"]]),
            scheduled=len(plan["schedule"]), remaining=len(pending),
            completed=sum(len(b["pairs"]) for b in batches),
            batches=[dict(environment=b["environment"], pairs=len(b["pairs"]),
                          excluded=b.get("excludedAttempts", [])) for b in batches],
            fullPlanned=sum(r["fullPlanned"] for r in pending), s2Planned=sum(r["s2Planned"] for r in pending))
    with (dest / "remaining.csv").open("x", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames="profile round index case first fullPlanned s2Planned afterDigest".split(),
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    save(dest / "progress.json", summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--batch", action="append", nargs="+", required=True)
    parser.add_argument("--interrupted", action="append", type=Path, default=[])
    parser.add_argument("--recovered-medium-r1", type=Path, action="append", default=[])
    args = parser.parse_args()
    build(args.destination, args.batch, args.interrupted, args.recovered_medium_r1)
