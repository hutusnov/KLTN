"""Audit a fresh full-matrix/S2 pair. No S1 archives or projected observations."""
import argparse
import json
import math
from pathlib import Path

from netpolguard.diff import compare
from netpolguard.probe_planner.relation_pilot import plan_relations
from netpolguard.probe_planner import build_plan
from netpolguard.runtime.runner import to_oam
from scripts.audit_scale_method import CONFIG
from scripts.audit_paired_identity import identity
from scripts.audit_scale_oam import derive
from scripts.audit_scale_policies import compare as compare_policies, index
from scripts.score_single_node import check, read, verify_pairs

FULL, S2 = "full-matrix", "change-aware"
RULE = "relation-endpoints-v1"


def measure(root, tam, plan, policies):
    """Require the declared subset, all its replica pairs and reproducible outcomes."""
    strategy = plan["strategy"]
    check(read(root / "logical-plan.json") == plan, f"Wrong planner or input: {root}")
    check(read(root / "tam.json") == tam, root)
    evidence, oam, report = [read(root / f"{key}.json") for key in ("evidence", "oam", "report")]
    ids = {r["relationId"] for r in plan["selectedRelations"]}
    check(evidence["effectiveConfig"] == CONFIG and
          evidence["selection"]["relationIds"] == sorted(ids), root)
    check(oam["strategy"] == strategy and report["strategy"] == strategy, root)
    check(evidence["planning"] == {k: plan[k] for k in ("selectionRule", "manifestDigests", "tamSha256")}
          and evidence["selection"]["tamSha256"] == plan["tamSha256"]
          and evidence["selection"]["strategy"] == strategy, "Plan provenance mismatch")
    check(report.get("executionMode") == "runtime" and report.get("runtimeExecuted") is bool(ids)
          and report.get("runtimeStatus") == evidence["status"] == report["orchestration"].get("status"),
          "Runtime report mismatch")
    config = {k: CONFIG[k] for k in ("attempts", "timeoutSeconds", "retryIntervalSeconds", "settleSeconds")}
    check(to_oam(tam, evidence, config, relation_ids=ids, strategy=strategy) == oam,
          f"Raw evidence differs from OAM: {root}")
    replay = compare(tam, oam)
    check(not replay["issues"] and all(report.get(k) == v for k, v in replay.items()), root)
    timing = read(root.with_name(root.name + ".time.json"))
    check(0 < timing["elapsed"] <= read(root.parent / "elapsed.json")["wallSeconds"], root)
    check(timing["exit"] == replay["exitCode"] == report["orchestration"]["exitCode"], root)
    subset = dict(tam, relations=[r for r in tam["relations"] if r["id"] in ids])
    labels = {rid: label for rid, label, _ in derive(subset, oam, bool(ids))}
    check({r["relationId"]: r["classification"] for r in replay["relations"]} ==
          {r["id"]: labels.get(r["id"], "untested") for r in tam["relations"]}, root)
    if not ids:
        check(evidence["status"] == "not-run" and evidence["reason"] == "empty-logical-plan"
              and not evidence.get("samples") and not evidence.get("sourceInventory"), root)
        return labels, 0, None
    check(evidence["status"] == "complete" and evidence["inventoryStable"] is True, root)
    check(evidence["probeResources"]["cpuLimit"] == CONFIG["probeCpuLimit"], root)
    compare_policies(index(policies), index(evidence["policySnapshot"]["policies"]))
    n = verify_pairs(subset, evidence, oam)
    _, actual = identity(evidence, subset)
    check(n == actual, root)
    return labels, n, {k: evidence[k] for k in ("originalInventory", "controlInventory", "controlConfig", "policySnapshot")}


def differences(full, selected):
    check(selected.keys() <= full.keys(), "Unknown relation")
    reference = {k: v for k, v in full.items() if v != "match"}
    detected = {k: v for k, v in selected.items() if v != "match"}
    hit = sum(detected.get(k) == v for k, v in reference.items())
    return {"referenceDrift": reference, "selectedDrift": detected,
            "omittedDrift": sorted(reference.keys() - selected.keys()),
            "disagreementOnTested": sorted(k for k in selected if selected[k] != full[k]),
            "untested": sorted(full.keys() - selected.keys()),
            "sameDirectionRecall": hit / len(reference) if reference else None}


def branch_times(folder):
    order = read(folder / "order.json")["order"]
    check(order in ([FULL, S2], [S2, FULL]), "Invalid branch order")
    times = {}
    previous = None
    for strategy in order:
        data = read(folder / strategy / "elapsed.json")
        start, end, wall = (data.get(k) for k in ("startMonotonic", "endMonotonic", "wallSeconds"))
        check(all(type(v) in (int, float) and math.isfinite(v) for v in (start, end, wall))
              and end > start and wall == end - start, "Inconsistent branch clock")
        check(previous is None or start >= previous, "Overlapping branches or incorrect order")
        previous = end
        times[strategy] = wall
    return times


def probe_window(evidence, elapsed):
    window = evidence.get("stageSeconds", {}).get("probeWindow")
    if not evidence.get("samples"):
        check(evidence["status"] == "not-run" and window is None, "Unexpected empty window")
        return None
    check(type(window) in (int, float) and math.isfinite(window)
          and 0 < window <= elapsed, "Invalid probe window")
    return window


def replay_guard(tam, before, after, selected, evidence, *, require_guard=False):
    """A retrospective check is not evidence that the runtime guard executed."""
    if not selected and "emptyScopeInventory" in evidence:
        inventory = evidence["emptyScopeInventory"]
        check(inventory.keys() == {w["id"] for w in tam["workloads"]}, "Incomplete empty scope")
        live = plan_relations(tam, before, after, tam, inventory=inventory)
        check(evidence.get("liveScope") == dict(missing=live["selected"], fallbackReason=live["fallbackReason"]),
              "Empty scope disagrees with replay")
        if live["selected"]:
            check(evidence["status"] == "failed", "Expected guard failure")
        else:
            check(evidence["status"] == "not-run" and evidence.get("reason") == "empty-logical-plan",
                  "Expected empty plan")
        return "emptyScopeChecked", live["selected"]
    if not selected:
        check(evidence["status"] == "not-run" and evidence.get("reason") == "empty-logical-plan"
              and not evidence.get("originalInventory") and "liveScope" not in evidence,
              "Unexpected skipped evidence")
        return "noS2Inventory", []
    check(evidence["status"] == "complete" and evidence.get("inventoryStable") is True,
          "Incomplete S2 observation")
    if len(selected) == len(tam["relations"]):
        check("liveScope" not in evidence, "Unexpected full selection guard")
        return "fullSelection", []
    live = plan_relations(tam, before, after, tam, inventory=evidence["originalInventory"])
    missing = sorted(set(live["selected"]) - selected)
    if "liveScope" not in evidence:
        check(not require_guard, "Missing runtime selector check")
        return "replayOnly", missing
    check(evidence["liveScope"] == dict(missing=missing, fallbackReason=live["fallbackReason"]),
          "Recorded guard disagrees with replay")
    check(not missing, "Complete S2 observation despite guard failure")
    return "recordedGuard", []


def audit(folder, before, tams, *, require_guard=False):
    after = read(folder / "after.json")
    observations = {FULL: {}, S2: {}}
    attempts = {FULL: 0, S2: 0}
    times, fallback, runs = branch_times(folder), {}, set()
    windows = {FULL: {}, S2: {}}
    for app, tam in tams.items():
        plan = build_plan(tam, S2, before, after, tam, selection_rule=RULE)
        if plan["fallbackReason"]:
            fallback[app] = plan["fallbackReason"]
        inventory = None
        for strategy, expected in [(FULL, build_plan(tam)), (S2, plan)]:
            root = folder / strategy / app
            labels, count, original = measure(root, tam, expected, after)
            evidence = read(root / "evidence.json")
            if strategy == S2 and (require_guard or "liveScope" in evidence):
                ids = {r["relationId"] for r in plan["selectedRelations"]}
                replay_guard(tam, before, after, ids, evidence, require_guard=require_guard)
            run_id = evidence["runId"]
            elapsed = read(root.parent / (app + ".time.json"))["elapsed"]
            windows[strategy][app] = probe_window(evidence, elapsed)
            check(run_id and run_id not in runs, "Reused run ID")
            runs.add(run_id)
            if strategy == FULL:
                inventory = original
            elif count:
                check(inventory == original, f"Inventory or policy changed: {app}")
            observations[strategy].update({app + "/" + k: v for k, v in labels.items()})
            attempts[strategy] += count
    check(attempts[FULL] > 0, "No reference measurement")
    return {"selectionRule": RULE, "fallback": fallback, "attempts": attempts,
            "order": list(times), "probeWindowSeconds": windows,
            "probeWindowReductionPct": {
                app: None if windows[S2][app] is None else
                100 * (1 - windows[S2][app] / windows[FULL][app]) for app in tams},
            "strategyWallSeconds": times, "timeReductionPct": 100 * (1 - times[S2] / times[FULL]),
            "probeReductionPct": 100 * (1 - attempts[S2] / attempts[FULL]),
            **differences(observations[FULL], observations[S2])}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path)
    parser.add_argument("inputs", type=Path)
    args = parser.parse_args()
    tams = {p.parent.name: read(p) for p in args.inputs.glob("*/tam.json")}
    print(json.dumps(audit(args.case, read(args.case.parent / "before.json"), tams), indent=2))
