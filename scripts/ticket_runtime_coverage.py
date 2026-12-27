"""Audit unique relation coverage separately from repeated paired measurements."""
from statistics import median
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


def sequence(root, order):
    import json
    stages = ("selected", "reference") if order == "selected" else ("reference", "selected")
    a, b = [read(root / s / "synthetic/evidence.json") for s in stages]
    for key in ("inventory", "originalInventory", "controlInventory", "policySnapshot",
                "policySnapshotSha256", "context", "tamScope"):
        check(a[key] == b[key] and a[key], "Different " + key)
    check(a["inventoryStable"] and b["inventoryStable"] and a["runId"] != b["runId"], "Inventory")
    first, second = [read(root / s / "synthetic.time.json") for s in stages]
    commands = [json.loads(line) for line in (root / "commands.jsonl").read_text().splitlines()]
    between = [x for x in commands if first["start"] <= x["time"] <= second["end"]]
    check(len(between) == 1 and first["end"] <= between[0]["time"] <= second["start"]
          and between[0]["command"][:3] == ["kubectl", "--context", a["context"]]
          and between[0]["command"][5:7] == ["get", "ns"], "Unexpected command between probes")
    return dict(gapSeconds=second["start"] - first["end"],
                elapsedSeconds=second["end"] - first["start"], policySha256=a["policySnapshotSha256"])


def selected_first_cost(rows):
    subset = [r for r in rows if r["first"] == "selected"]
    controls = [r for r in subset if r["selectedExit"] == 3]
    check(all(r["selectedExit"] in (1, 3) for r in subset), "Unsupported outcome")
    return dict(pairs=len(subset), sequentialControls=len(controls),
                measuredControlSeconds=sum(r["sequence"]["elapsedSeconds"] for r in controls),
                controlReferenceSeconds=sum(r["reference"]["command"] for r in controls),
                referenceSeconds=sum(r["reference"]["command"] for r in subset),
                reconstructedGateSeconds=sum(r["sequence"]["elapsedSeconds"] if r["selectedExit"] == 3
                                             else r["s2"]["command"] for r in subset))


def timing(root, stage):
    path = root / stage
    clock = read(path / "synthetic.time.json")
    evidence = read(path / "synthetic/evidence.json")
    wall, window = clock["elapsed"], evidence["stageSeconds"]["probeWindow"]
    cmd = clock["cmd"]
    strategy = "full-matrix" if stage == "reference" else "change-aware"
    check(cmd[cmd.index("--strategy") + 1] == strategy, "Wrong strategy")
    check(0 < window <= wall and abs(clock["end"] - clock["start"] - wall) < 0.1
          and abs(window - evidence["durationSeconds"]) < 0.01, "Invalid timing")
    return dict(command=wall, probeWindow=window)


def reductions(rows, field):
    full = [row["reference"][field] for row in rows]
    selected = [row["s2"][field] for row in rows]
    retry = sum(a for a, row in zip(full, rows) if row["selectedExit"] == 3)
    return dict(referenceSeconds=sum(full), selectedSeconds=sum(selected),
                medianPairReductionPct=median(100 * (1 - b / a) for a, b in zip(full, selected)),
                totalReductionPct=100 * (1 - sum(selected) / sum(full)),
                hypotheticalExtraSeconds=retry,
                hypotheticalConfirmedReductionPct=100 * (1 - (sum(selected) + retry) / sum(full)))


def timing_summary(rows):
    groups = {"all": rows, "fault": [r for r in rows if r["drift"]],
              "control": [r for r in rows if not r["drift"]]}
    for size in sorted({len(r["full"]) for r in rows}):
        groups[str(size)] = [r for r in rows if len(r["full"]) == size]
    paired = {r["case"] for r in rows if r["first"] == "reference"} & {
        r["case"] for r in rows if r["first"] == "selected"}
    for order in ("reference", "selected"):
        groups[order + "FirstPaired"] = [r for r in rows if r["first"] == order and r["case"] in paired]
    return {key: dict(pairs=len(group), command=reductions(group, "command"),
                      probeWindow=reductions(group, "probeWindow")) for key, group in groups.items() if group}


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
                         sequence=sequence(root, order),
                         reference=timing(root, "reference"), s2=timing(root, "selected"),
                         selectedExit=stages["selected"]["exitCode"]))
    return dict(summary=summarize(rows, tam), timing=timing_summary(rows),
                selectedFirst=selected_first_cost(rows), trials=rows)


if __name__ == "__main__":
    parent, output = map(Path, sys.argv[1:])
    check(not output.exists(), "Choose a new output")
    save(output, replay(parent))
