"""Audit unique relation coverage separately from repeated paired measurements."""
from collections import Counter
from pathlib import Path
import sys

from scripts.ticket_projection import DOCS, SOURCE, audit, check, check_subset, inputs, read, save
from scripts.run_ticket_slice import WEB, FARES


def trials():
    for run, cases, order in (("50485946444", ("config", "station"), "reference"),
                              ("50487524663", WEB, "reference"), ("50488921820", WEB, "selected")):
        for case in cases:
            yield run, case, order, f"ticket-{run}-{case}"
    for run, order in (("50642984717", "reference"), ("50641534152", "selected")):
        for case in FARES:
            yield run, case, order, f"ticket-{case}-{run}-1"
    for order in ("reference", "selected"):
        yield "50645625007", "price-wide", order, f"ticket-price-wide-{order}-50645625007-1"


def summarize(rows, tam):
    keys = [(r["case"], r["first"]) for r in rows]
    check(len(keys) == len(set(keys)), "Duplicate case and order")
    ids = {r["id"] for r in tam["relations"]}
    check(len(ids) == len(tam["relations"]), "Duplicate TAM id")
    full, selected, drift = Counter(), Counter(), Counter()
    retry = 0
    for row in rows:
        a, b = row["full"], row["selected"]
        check(len(set(a)) == len(a) and len(set(b)) == len(b), "Duplicate attempt")
        check(row["drift"].keys() <= set(b) <= set(a) <= ids, "Relation scope")
        check(row["selectedExit"] == (1 if row["drift"] else 3), "Unexpected CI outcome")
        full.update(a)
        selected.update(b)
        drift.update(row["drift"].keys())
        if row["selectedExit"] == 3:
            retry += len(a)
    return dict(pairs=len(rows), uniqueFull=len(full), uniqueSelected=len(selected),
                uniqueDrift=len(drift), totalRelations=len(ids), missing=sorted(ids-full.keys()),
                byIntent={mode: dict(Counter(r["expected"] for r in tam["relations"] if r["id"] in counts))
                          for mode, counts in (("reference", full), ("selected", selected))},
                fullAttempts=sum(full.values()), selectedAttempts=sum(selected.values()),
                inconclusive=sum(r["selectedExit"] == 3 for r in rows),
                hypotheticalExtraFullAttempts=retry, driftOccurrences=sum(drift.values()),
                coverage={k: [full[k], selected[k], drift[k]] for k in sorted(full)})


def replay(parent):
    tam = read(SOURCE / "tam.json")
    expected = read(DOCS / "ticket-projection-extended.json")["cases"]
    wide = read(DOCS / "ticket-wide.json")["trials"]
    rows = []
    for (run, case, order, folder), ref in zip(trials(), expected + wide, strict=True):
        root = parent / folder / "trial"
        result = audit(root, case)
        check(result["commit"] == ref["commit"] and result.get("first", "reference") == order
              and ref["case"] == case and ref["first"] == order, folder)
        files = inputs(case)
        for key in ("tam", "before", "after", "plan"):
            check(read(root / (key + ".json")) == files[key], key)
        check_subset(tam, files["tam"])
        full = [r["id"] for r in files["tam"]["relations"]]
        selected = result["selected"]
        stages = result["stages"]
        drift = result["comparison"]["referenceDrift"]
        check(stages["reference"]["attempts"] == len(full) and
              stages["selected"]["attempts"] == len(selected), "Attempt count")
        if case == "price-wide":
            check(result == ref, "Wide replay")
        else:
            check(drift == ref["observed"], "Reference replay")
        rows.append(dict(run=run, case=case, first=order, commit=result["commit"],
                         full=full, selected=selected, drift=drift,
                         selectedExit=stages["selected"]["exitCode"]))
    return dict(summary=summarize(rows, tam), trials=rows)


if __name__ == "__main__":
    parent, output = map(Path, sys.argv[1:])
    check(not output.exists(), "Choose a new output")
    save(output, replay(parent))
