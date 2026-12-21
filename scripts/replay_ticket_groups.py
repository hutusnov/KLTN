"""Count unique relations only after replaying complete five-stage trials."""
from pathlib import Path
import sys

from scripts.audit_ticket_slice import audit
from scripts.ticket_groups import DOCS, SOURCE, check, read, save


def coverage(old, groups, total):
    seen = set()
    rows = []
    for name, ids in groups:
        check(ids and ids <= total, "Invalid relation set")
        check(name not in {r["case"] for r in rows}, "Duplicate batch")
        rows.append(dict(case=name, relations=len(ids), newAgainstOriginal=sorted(ids - old)))
        seen.update(ids)
    check(rows and old <= total, "Missing or invalid evidence")
    return dict(original=len(old), groups=rows, uniqueInGroups=len(seen),
                added=sorted(seen - old), combined=len(old | seen), missing=sorted(total - old - seen))


def replay(folders):
    previous = read(DOCS / "ticket-coverage.json")["trials"]
    old = {rid for trial in previous for rid in trial["full"]}
    total = {r["id"] for r in read(SOURCE / "tam.json")["relations"]}
    expected = {f"group-{g['batch']}": g for g in read(DOCS / "ticket-groups.json")["groups"]}
    trials, groups = [], []
    for folder in folders:
        root = folder / "trial"
        name = read(root / "run.json")["case"]
        key = name.removeprefix("db")
        check(key in expected, "Unexpected case")
        row = audit(root, name)
        static = expected[key]
        ids = {r["id"] for r in read(root / "tam.json")["relations"]}
        check(len(ids) == static["relations"] and row["selected"] == static["selected"]
              and row["comparison"]["referenceDrift"] == static["predicted"], "Static comparison")
        groups.append((key, ids))
        trials.append(dict(artifact=folder.name, **row))
    return dict(coverage=coverage(old, groups, total), trials=trials)


if __name__ == "__main__":
    output, *folders = map(Path, sys.argv[1:])
    check(not output.exists(), "Choose a fresh output")
    save(output, replay(folders))
