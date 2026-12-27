"""Recompute paired S2 results from complete local blocks of one profile."""
import argparse
import csv
import json
from pathlib import Path
from statistics import median

from netpolguard.probe_planner import build_plan
from scripts.audit_s2_pair import FULL, S2, audit, measure
from scripts.prepare_s2 import (ROOT, STATION, TICKET, TICKET_PROFILES, station_cases, digest,
                                PROFILES, prepare, read, check, save)


def describe(pairs):
    reductions = [p["timeReductionPct"] for p in pairs]
    windows = [p["probeWindowReductionPct"][p["app"]] for p in pairs]
    measured = [x for x in windows if x is not None]
    total = sum(len(p["referenceDrift"]) for p in pairs)
    hits = sum(p["selectedDrift"].get(k) == v for p in pairs for k, v in p["referenceDrift"].items())
    attempts = {s: sum(p["attempts"][s] for p in pairs) for s in (FULL, S2)}
    return {"pairs": len(pairs), "attempts": attempts,
            "probeReductionPct": 100 * (1 - attempts[S2] / attempts[FULL]),
            "medianWallReductionPct": median(reductions),
            "slowerPairs": sum(x < 0 for x in reductions),
            "targetWindows": len(measured), "skippedTargetWindows": len(windows) - len(measured),
            "medianTargetWindowReductionPct": median(measured) if measured else None,
            "referenceDrifts": total, "directionHits": hits,
            "sameDirectionRecall": hits / total if total else None,
            "omittedDrifts": sum(len(p["omittedDrift"]) for p in pairs),
            "disagreements": sum(len(p["disagreementOnTested"]) for p in pairs),
            "noReferenceDriftPairs": sum(not p["referenceDrift"] for p in pairs)}


def interrupted_prefix(root, rows, apps):
    """Accept only consecutive verified trials before a documented restoration failure."""
    check(not (root / "complete.json").exists(), "Block already completed")
    verified = [i for i, row in enumerate(rows)
                if (root / ("case%02d" % row["index"]) / "verified.json").is_file()]
    n = len(verified)
    check(0 < n < len(rows) and verified == list(range(n)), "Invalid verified prefix")
    failed = rows[n]
    folder = root / ("case%02d" % failed["index"])
    check(read(folder / "order.json") == failed, "Interrupted order mismatch")
    expected = {"case%02d" % r["index"] for r in rows[:n+1]}
    check({p.name for p in root.glob("case*")} == expected, "Unexpected trial directories")
    failures = {}
    for app in apps:
        path = folder / "restored" / app / "evidence.json"
        if path.exists():
            evidence = read(path)
            if evidence.get("status") == "failed" and evidence.get("error"):
                failures[app] = evidence["runId"]
    check(failures, "Missing restoration failure evidence")
    return rows[:n], {"round": failed["round"], "index": failed["index"], "case": failed["key"],
                      "verifiedPrefix": n, "failedRestorationRuns": failures}


def ticket_diagnostics(plan, pairs):
    """Compare both strategies to provisional labels only after paired measurement."""
    data = plan["inputs"][TICKET]
    cases = (station_cases(data["baseline"]["items"], data["tam"]) if plan.get("profile") == STATION
             else read(ROOT / "applications/train-ticket/generated/cases.json"))
    check(digest(cases) == plan["caseDigest"], "Train Ticket case labels changed")
    labels = {TICKET + "/" + c["id"]: c["expected"]["labels"] for c in cases}
    intent = {r["id"]: r["expected"] for r in plan["inputs"][TICKET]["tam"]["relations"]}
    rows = []
    for pair in pairs:
        truth = labels[pair["key"]]
        check(truth.keys() == intent.keys(), "Incomplete provisional labels")
        expected = {}
        for rid, label in truth.items():
            if label != "match":
                check(label == ("under-permission" if intent[rid] == "allow" else "over-permission"),
                      "Incompatible drift direction")
                expected[TICKET + "/" + rid] = label
        full, selected = pair["referenceDrift"], pair["selectedDrift"]
        skipped = set(pair["untested"])
        check(not skipped.intersection(selected), "Alert on an untested relation")
        rows.append(dict(key=pair["key"], round=pair["round"], expectedDrift=expected,
                         matchedFullCount=sum(selected.get(k) == v for k, v in full.items()),
                         fullDriftCount=len(full),
                         selectedOnly=sorted(selected.keys() - full.keys()),
                         fullAlertsMatch=full == expected, selectedAlertsMatch=selected == expected,
                         missedByBoth=sorted(expected.keys() - full.keys() - selected.keys()),
                         untestedExpectedDrift=sorted(skipped.intersection(expected)),
                         untestedCount=len(skipped)))
    return dict(mainEvaluationEligible=False, caseDigest=plan["caseDigest"], comparisons=rows)


def bounded_prefix(root, rows):
    """A time limit prevented creation of the next trial, before any mutation."""
    check(not (root / "complete.json").exists(), "Block already completed")
    markers = list(root.glob("case*/budget-stop"))
    check(len(markers) == 1, "Expected one budget marker")
    marker = markers[0]
    folders = [root / ("case%02d" % r["index"]) for r in rows]
    check(marker.parent in folders[1:], "Invalid boundary")
    n = folders.index(marker.parent)
    check(set(root.glob("case*")) == set(folders[:n+1]), "Unexpected trial directories")
    check(list(marker.parent.iterdir()) == [marker], "Boundary trial started")
    check(all((d / "verified.json").is_file() for d in folders[:n]), "Missing verified trial")
    stamp = int(marker.read_text().strip())
    check(stamp >= read(root / "block.json")["start"], "Stale budget marker")
    log = (root.parent / "run.log").read_text().strip().splitlines()
    check(log and log[-1] == f"FileExistsError: [Errno 17] File exists: 'out/{marker.parent.name}'",
          "Missing boundary exit evidence")
    return rows[:n], {"round": rows[n]["round"], "nextIndex": rows[n]["index"],
                      "markerTime": stamp, "verifiedPrefix": n}


def recovered_medium_prefix(root, rows, plan):
    """Validate the specific medium R1 boot interruption separately from restoration failures."""
    from scripts.audit_s2_pair import compare_policies, index

    check(plan["profile"] == "medium" and rows == plan["schedule"][:18], "Wrong recovery schedule")
    check(not (root / "complete.json").exists(), "Unexpected completion")
    failed = root / "case06"
    marker = root / "case10"
    check(set(root.glob("case*")) == {root / f"case{i:02d}" for i in range(7)} | {marker}
          and list(marker.iterdir()) == [marker / "budget-stop"], "Unexpected trial layout")
    check(not (failed / "verified.json").exists() and not (failed / "restored").exists()
          and not (failed / FULL / "elapsed.json").exists() and (failed / S2 / "elapsed.json").is_file(),
          "Expected a partial full-matrix trial")
    check(read(failed / "order.json") == rows[6], "Wrong interrupted case")
    after = plan["cases"][rows[6]["key"]]["after"]
    check(read(failed / "after.json") == after, "Wrong interrupted policy")
    last = json.loads((root / "operations.jsonl").read_text().splitlines()[-1])
    check(last["exit"] == 0 and "apply" in last["cmd"] and last["body"] in after
          and last["body"] not in plan["before"], "Last mutation not confirmed")
    recovery = root.parent / "recovery18"
    log = (recovery / "previous.log").read_text()
    check("Started netpolguard-stop.timer" in log and "Finished netpolguard-stop.service" in log,
          "No timer evidence")
    current = [dict(obj, kind="NetworkPolicy") for app in plan["inputs"]
               for obj in read(recovery / (app + ".json"))["items"]]
    compare_policies(index(after), index(current))
    return rows[:6], {"round": 1, "index": 6, "case": rows[6]["key"], "verifiedPrefix": 6,
                      "reason": "instance shutdown during full matrix", "baselineRestored": False}


def validate_large_block(plan, root, node):
    from scripts.prepare_s2 import schedule_snapshot
    from scripts.s2_large_plan import summarize

    check(read(root / "schedule.json") == schedule_snapshot(plan), "Large schedule or input changed")
    budget = summarize(plan)
    placement = read(root / "preflight-probe-placement.json")
    expected = sum(app["probePods"] for app in budget["full"].values())
    check(placement["passed"] is True and placement["probePods"] == expected
          and set(placement["nodes"]) == {node["metadata"]["name"]}, "Large placement mismatch")
    row = placement["nodes"][node["metadata"]["name"]]
    check(row["eligible"] is True and row["passed"] is True and row["probePods"] == expected
          and row["occupiedPods"] >= budget["residentPods"]
          and row["occupiedPods"] + expected <= int(node["status"]["allocatable"]["pods"])
          and all(row[k] == 0 for k in ("podShortfall", "cpuShortfallMilli", "memoryShortfallMi")),
          "Large capacity mismatch")


def collect(plan, folders, *, interrupted=(), bounded=(), recovered=()):
    tams = {a: d["tam"] for a, d in plan["inputs"].items()}
    runs, seen, pairs = set(), set(), []
    environment = None

    def unique(folder):
        for app in tams:
            rid = read(folder / app / "evidence.json")["runId"]
            check(rid and rid not in runs, "Repeated run ID")
            runs.add(rid)

    def baseline(folder):
        unique(folder)
        for app, tam in tams.items():
            labels, _, _ = measure(folder / app, tam, build_plan(tam), plan["before"])
            check(set(labels.values()) == {"match"}, "Unmatched baseline or restoration")

    check(set(recovered).issubset(folders) and not set(recovered).intersection([*interrupted, *bounded]),
          "Invalid recovery block")
    boundaries = []
    check(set(bounded).issubset(folders) and not set(bounded).intersection(interrupted),
          "Invalid bounded block")
    excluded = []
    check(set(interrupted).issubset(folders), "Unknown interrupted block")
    for root in folders:
        block = read(root / "block.json")
        rows = block["rows"]
        check(rows, "Empty block")
        if plan["profile"] in TICKET_PROFILES:
            check(read(root / "schedule.json").get("caseDigest") == plan["caseDigest"],
                  "Train Ticket label snapshot mismatch")
        if root not in interrupted and root not in bounded and root not in recovered:
            done = read(root / "complete.json")
            check(done["pairs"] == len(rows) and done["end"] >= block["start"], "Incomplete block")
        check(read(root / "before.json") == plan["before"], "Baseline changed")
        nodes = read(root / "nodes.json")["items"]
        check(len(nodes) == 1, "Expected one node")
        if plan["profile"] == "large":
            validate_large_block(plan, root, nodes[0])
        info = nodes[0]["status"]
        current = {"git": block["git"], "kubernetes": read(root / "version.json")["serverVersion"]["gitVersion"],
                   "cilium": read(root / "cilium.json"), "capacity": info["capacity"],
                   "kubelet": info["nodeInfo"]["kubeletVersion"]}
        check(all(current.values()) and environment in (None, current), "Mixed or missing environment")
        environment = current
        for app, inputs in plan["inputs"].items():
            for key, value in inputs.items():
                check(read(root / "inputs" / app / (key + ".json")) == value, "Changed inputs")
        round_rows = [r for r in plan["schedule"] if r["round"] == rows[0]["round"]]
        check(any(rows == round_rows[i:i + len(rows)] for i in range(len(round_rows))),
              "Schedule is not a contiguous block")
        if root in interrupted:
            rows, failure = interrupted_prefix(root, rows, tams)
            excluded.append(failure)
        if root in recovered:
            rows, failure = recovered_medium_prefix(root, rows, plan)
            excluded.append(failure)
        if root in bounded:
            rows, boundary = bounded_prefix(root, rows)
            boundaries.append(boundary)
        for i in range(3):
            baseline(root / f"baseline{i}")
        for row in rows:
            slot = row["round"], row["index"]
            check(row in plan["schedule"] and slot not in seen, "Unexpected or duplicate slot")
            seen.add(slot)
            case = plan["cases"][row["key"]]
            folder = root / ("case%02d" % row["index"])
            check(read(folder / "order.json") == row and read(folder / "after.json") == case["after"],
                  "Different order or mutation")
            for strategy in row["order"]:
                unique(folder / strategy)
            baseline(folder / "restored")
            result = audit(folder, plan["before"], tams)
            check(result == read(folder / "verified.json") and result["attempts"] == case["plannedAttempts"],
                  "Pair summary or attempt count mismatch")
            check(result["order"] == row["order"], "Recomputed order mismatch")
            pairs.append({**result, **row, "app": case["app"], "block": str(root)})
    check(pairs, "No evidence")
    missing = [r for r in plan["schedule"] if (r["round"], r["index"]) not in seen]
    pairs.sort(key=lambda p: (p["round"], p["index"]))
    extra = {}
    if plan["profile"].startswith("extended-"):
        from scripts.s2_destinations import diagnostics
        extra["diagnostic"] = diagnostics(plan, pairs)
    return {**extra, "profile": plan["profile"], "environment": environment, "missing": missing,
            "scheduleComplete": not missing, "overall": describe(pairs),
            "byApplication": {app: describe(group) for app in tams
                              if (group := [p for p in pairs if p["app"] == app])},
            "byFirstStrategy": {s: describe(group) for s in (FULL, S2)
                                if (group := [p for p in pairs if p["order"][0] == s])},
            **({"diagnostic": ticket_diagnostics(plan, pairs)} if plan["profile"] in TICKET_PROFILES else {}),
            **({"budgetStops": boundaries} if boundaries else {}),
            **({"excludedAttempts": excluded} if excluded else {}), "pairs": pairs}


def order_diagnostic(pairs):
    """Match identical cases across disjoint round pairs within a collected profile."""
    slots = {}
    for pair in pairs:
        slot = pair["key"], pair["round"]
        check(slot not in slots and pair["round"] in range(1, 6), "Invalid order slot")
        check(pair["order"] in ([FULL, S2], [S2, FULL]), "Unexpected strategy order")
        slots[slot] = pair
    matched, unmatched = [], []
    for (key, n), row in sorted(slots.items()):
        other = n+1 if n % 2 else n-1
        if (key, other) not in slots:
            unmatched.append({"case": key, "round": n})
            continue
        if n % 2 == 0:
            continue
        partner = slots[key, other]
        check(row["order"] == partner["order"][::-1], "Expected reversed order")
        values = {r["order"][0]: r["timeReductionPct"] for r in (row, partner)}
        matched.append({"case": key, "rounds": [n, other], "reductionPctByFirst": values,
                        "s2FirstMinusFullFirstPp": values[S2] - values[FULL]})
    differences = [x["s2FirstMinusFullFirstPp"] for x in matched]
    return {"observations": len(pairs), "matched": matched, "unmatched": unmatched,
            "medianDifferencePp": median(differences) if differences else None}


def published_row(pair):
    windows = pair["probeWindowSeconds"]
    app = pair["app"]
    return dict(index=pair["index"], case=pair["key"], first=pair["order"][0],
                fullAttempts=pair["attempts"][FULL], s2Attempts=pair["attempts"][S2],
                fullSeconds=pair["strategyWallSeconds"][FULL], s2Seconds=pair["strategyWallSeconds"][S2],
                reductionPct=pair["timeReductionPct"], fullTargetWindow=windows[FULL][app],
                s2TargetWindow=windows[S2][app], referenceDrift=json.dumps(pair["referenceDrift"]),
                selectedDrift=json.dumps(pair["selectedDrift"]), untestedCount=len(pair["untested"]))


def verify_round(result, folder):
    """Compare a single published round with independently audited raw inputs."""
    pairs = result["pairs"]
    check([p["index"] for p in pairs] == list(range(18)) and len({p["round"] for p in pairs}) == 1,
          "Expected one complete round")
    summary = {k: v for k, v in result.items() if k not in ("pairs", "missing")}
    summary.update(round=pairs[0]["round"], remaining=len(result["missing"]))
    check(read(folder / "summary.json") == summary, "S2 summary mismatch")
    with (folder / "pairs.csv").open(encoding="utf8", newline="") as f:
        reader = csv.DictReader(f)
        check(reader.fieldnames == list(published_row(pairs[0])), "S2 CSV header")
        rows = list(reader)
    check(len(rows) == len(pairs), "S2 CSV length")
    for row, pair in zip(rows, pairs):
        expected = published_row(pair)
        check(row.keys() == expected.keys(), "Unexpected CSV column")
        for key, value in expected.items():
            check(row[key] == ("" if value is None else str(value)), f"S2 {pair['key']} {key}")
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    from scripts.run_s2_block import block_plan
    parser.add_argument("profile", choices=(*PROFILES, "large"))
    parser.add_argument("output", type=Path)
    parser.add_argument("folders", nargs="+", type=Path)
    parser.add_argument("--verify-round", type=Path)
    parser.add_argument("--order-diagnostic", action="store_true")
    parser.add_argument("--interrupted", type=Path, action="append", default=[],
                        help="Also list this block in folders. Require an evidenced failed restoration.")
    parser.add_argument("--bounded", type=Path, action="append", default=[],
                        help="Require a documented stop before the next trial and verify the preceding pairs.")
    parser.add_argument("--recovered-medium-r1", type=Path, action="append", default=[])
    args = parser.parse_args()
    result = collect(block_plan(args.profile), args.folders, interrupted=args.interrupted, bounded=args.bounded,
                     recovered=args.recovered_medium_r1)
    if args.verify_round:
        verify_round(result, args.verify_round)
    if args.order_diagnostic:
        result["orderDiagnostic"] = order_diagnostic(result["pairs"])
    save(args.output, result)
    print(json.dumps({"scheduleComplete": result["scheduleComplete"], **result["overall"]}))
