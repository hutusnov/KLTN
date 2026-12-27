"""Account for every planned dashboard pair, including failed attempts."""
from pathlib import Path
import sys
from statistics import median
from scripts.ticket_shared_controls import timing
from tempfile import TemporaryDirectory
from zipfile import BadZipFile

from scripts.ticket_scale_repeats import SIZES, check, one, read, save, series, unpack


def schedule(commit, rounds):
    check(isinstance(commit, str) and len(commit) == 40 and
          all(c in "0123456789abcdef" for c in commit), "Expected full Git SHA")
    check(type(rounds) is int and rounds > 0, "Expected positive round count")
    return [dict(round=i, case=case, first=first, commit=commit)
            for i in range(1, rounds + 1) for case in SIZES
            for first in (("reference", "selected") if i % 2 else ("selected", "reference"))]


def summarize(rows):
    times = [timing(r) for r in rows]
    total = hits = extra = reversed_direction = 0
    for row in rows:
        comparison = row["comparison"]
        full, selected = (comparison[k + "Drift"] for k in ("reference", "selected"))
        total += len(full)
        hits += sum(selected.get(k) == v for k, v in full.items())
        extra += len(selected.keys() - full.keys())
        reversed_direction += sum(full[k] != selected[k] for k in full.keys() & selected.keys())
    return dict(pairs=len(rows), referenceAlerts=total, sameDirection=hits,
                missing=total-hits-reversed_direction, wrongDirection=reversed_direction,
                selectedOnly=extra, sameDirectionRecall=hits/total if total else None,
                medianCommandReductionPct=median(t["commandReductionPct"] for t in times),
                medianEstimatedReductionPct=median(t["estimatedReductionPct"] for t in times))


def order_summary(rows):
    report = {}
    for case in SIZES:
        groups = {}
        for first in ("reference", "selected"):
            group = [r for r in rows if r["case"] == case and r["first"] == first]
            if group:
                groups[first] = summarize(group)
        if groups:
            report[case] = groups
    return report


def ledger(folder, plan):
    slots = schedule(plan["commit"], plan["rounds"])
    attempts = plan["attempts"]
    check(len(attempts) == len(slots), "Keep every planned slot")
    rows, records = [], []
    for slot, entry in zip(slots, attempts):
        check(all(entry[k] == slot[k] for k in ("round", "case", "first")), "Wrong slot")
        record = dict(slot, **{k: entry[k] for k in ("archive", "sha256", "reason") if k in entry})
        records.append(record)
        if not entry.get("archive"):
            check(isinstance(entry.get("reason"), str) and entry["reason"].strip(), "Missing reason")
            record["status"] = "unavailable"
            continue
        try:
            with TemporaryDirectory() as tmp:
                unpack(folder / entry["archive"], Path(tmp), entry["sha256"])
                row = one(Path(tmp), entry["case"], entry["first"])
                check(row["commit"] == slot["commit"], "Wrong revision")
        except (OSError, BadZipFile, ValueError, KeyError, IndexError, TypeError) as exc:
            record.update(status="invalid", error=f"{type(exc).__name__}: {exc}")
            continue
        rows.append(dict(row, archive=entry["archive"], sha256=entry["sha256"], round=entry["round"]))
        record.update(status="verified", comparison=row["comparison"])
    result = dict(commit=plan["commit"], planned=len(slots), attempts=records, complete=False)
    try:
        result["series"] = series(rows) if rows else {}
    except ValueError as exc:
        result["seriesError"] = str(exc)
        return result
    result.update(byScaleAndOrder=order_summary(rows), verifiedPairs=len(rows), complete=len(rows) == len(slots))
    return result


if __name__ == "__main__":
    if sys.argv[1] == "--plan":
        revision, count, target = sys.argv[2:]
        check(not Path(target).exists(), "Choose a new plan path")
        slots = schedule(revision, int(count))
        for slot in slots:
            del slot["commit"]
            slot["reason"] = "pending"
        save(Path(target), dict(commit=revision, rounds=int(count), attempts=slots))
        sys.exit(0)
    manifest, out = map(Path, sys.argv[1:])
    check(not out.exists(), "Choose a new output path")
    report = ledger(manifest.parent, read(manifest))
    save(out, report)
    if not report["complete"]:
        raise SystemExit("Incomplete evidence. See ledger.")
