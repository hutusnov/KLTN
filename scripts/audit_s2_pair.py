"""Audit a fresh full-matrix/S2 pair. No S1 archives or projected observations."""
import argparse
import json
import math
from pathlib import Path

from netpolguard.diff import compare
from netpolguard.probe_planner import build_plan
from netpolguard.runtime.runner import to_oam
from scripts.audit_scale_method import CONFIG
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
    check(evidence["planning"]["selectionRule"] == plan["selectionRule"], root)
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
    check(len(evidence["samples"]) == n and all(
        len(s["controlEvidence"]["before"]) == 3 and len(s["controlEvidence"]["after"]) == 2
        for s in evidence["samples"]), root)
    check(len(evidence["cleanup"]) == sum(map(len, evidence["sourceInventory"].values())), root)
    check(all(c["deleted"] is True for c in evidence["cleanup"]), root)
    mapping = {(m["namespace"], m["probeName"]): m["originalUID"] for m in evidence["sourceMapping"]}
    check(len(mapping) == len(evidence["sourceMapping"]) == len(evidence["cleanup"]), root)
    for src in {r["source"] for r in subset["relations"]}:
        copied = [mapping[p["namespace"], p["name"]] for p in evidence["sourceInventory"][src]]
        check(sorted(copied) == sorted(p["uid"] for p in evidence["originalInventory"][src]),
              f"Missing or duplicated source replica: {src}")
    return labels, n, evidence["originalInventory"]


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


def audit(folder, before, tams):
    after = read(folder / "after.json")
    observations = {FULL: {}, S2: {}}
    attempts = {FULL: 0, S2: 0}
    times, fallback, runs = {}, {}, set()
    for strategy in observations:
        wall = read(folder / strategy / "elapsed.json")["wallSeconds"]
        check(math.isfinite(wall) and wall > 0, strategy)
        times[strategy] = wall
    for app, tam in tams.items():
        plan = build_plan(tam, S2, before, after, tam, selection_rule=RULE)
        if plan["fallbackReason"]:
            fallback[app] = plan["fallbackReason"]
        inventory = None
        for strategy, expected in [(FULL, build_plan(tam)), (S2, plan)]:
            root = folder / strategy / app
            labels, count, original = measure(root, tam, expected, after)
            run_id = read(root / "evidence.json")["runId"]
            check(run_id and run_id not in runs, "Reused run ID")
            runs.add(run_id)
            if strategy == FULL:
                inventory = original
            elif count:
                check(inventory == original, f"Pod inventory changed: {app}")
            observations[strategy].update({app + "/" + k: v for k, v in labels.items()})
            attempts[strategy] += count
    check(attempts[FULL] > 0, "No reference measurement")
    return {"selectionRule": RULE, "fallback": fallback, "attempts": attempts,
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
