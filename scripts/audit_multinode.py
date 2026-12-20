"""Offline verification for direct Pod TCP tests in the same-node and cross-node fixtures."""
import argparse
import hashlib
import json
from pathlib import Path

from netpolguard.diff import compare
from netpolguard.runtime.controls import qualified
from netpolguard.runtime.runner import to_oam
from scripts.audit_paired_identity import identity
from scripts.audit_scale_policies import compare as compare_policy, index
from scripts.prepare_multinode_fixture import REPLICA_LABEL, STAGES, EXPECTED, documents, validate_fixture
from scripts.score_single_node import read, check, verify_pairs


def placement(evidence, layout, assignments):
    source = assignments["control"]
    target = assignments["npg-sentinel"]
    spread = layout in ("spread-api", "one-api")
    check(layout in ("same-node", "cross-node", "spread-api", "one-api", "spread-source", "one-source") and
          (source == target) == (layout == "same-node"), "Wrong topology")
    check(assignments == {"api": [source, target] if spread else target, "npg-sentinel": target,
                          "frontend": [source, target] if layout in ("spread-source", "one-source") else source, "control": source, "outsider": source}, "Unexpected nodes")
    original, probes = evidence["originalInventory"], evidence["sourceInventory"]
    check(set(original) == {"frontend", "api", "control", "outsider"}, "Workload inventory")
    check({k for k, v in probes.items() if v} == {"frontend", "control", "outsider"}, "Probe inventory")
    records = evidence["barrierBefore"]
    check(records == evidence["barrierAfter"] and {n["node"] for n in records} == {source, target}
          and len(records) == len({n["agentUID"] for n in records}) == len({source, target}), "Cilium nodes")
    nodes = {}
    for record in records:
        for ep in record["endpoints"]:
            uid = ep["podUID"]
            check(uid not in nodes and ep["revision"] >= record["repositoryRevision"]
                  and ep["identity"] is not None, "Endpoint state")
            nodes[uid] = record["node"]
    seen = set()
    for inventory in (original, probes, {"npg-sentinel": evidence["controlInventory"]}):
        for name, pods in inventory.items():
            if inventory is probes and not pods:
                continue
            expected = assignments[name] if isinstance(assignments[name], list) else [assignments[name]]
            check(sorted(p["node"] for p in pods) == sorted(expected), "Wrong Pod placement")
            for pod in pods:
                check(pod["uid"] not in seen and nodes.get(pod["uid"]) == pod["node"],
                      "Pod/node mismatch: " + name)
                seen.add(pod["uid"])
    check(seen == nodes.keys(), "Unexpected endpoint set")


def attempt_counts(evidence, oam):
    check(evidence["status"] == "complete" and evidence["inventoryStable"] is True, "Incomplete run")
    expected = [(p["namespace"], p["name"]) for pods in evidence["sourceInventory"].values() for p in pods]
    removed = [(p["namespace"], p["name"]) for p in evidence["cleanup"] if p["deleted"] is True]
    check(expected and len(set(expected)) == len(expected) == len(evidence["cleanup"])
          and sorted(expected) == sorted(removed), "Incomplete probe cleanup")
    samples = evidence["samples"]
    check(len(samples) == len(oam["attempts"]) > 0, "Unexpected raw sample count")
    check(all(qualified(sample) == (True, True) for sample in samples), "Invalid control evidence")
    controls = sum(len(sample["controlEvidence"][phase]) for sample in samples for phase in ("before", "after"))
    check(controls == 5 * len(samples), "Unexpected control count")
    return {"mainAttempts": len(samples), "controlAttempts": controls}


def source_outcomes(oam, nodes):
    attempts = {a["probeId"]: a["outcome"] for a in oam["attempts"]}
    pairs = [p for p in oam["plan"] if p["relationId"] == "frontend-to-api"]
    values = {p["source"]["node"]: attempts[p["id"]] for p in pairs}
    check(len(values) == len(pairs) == 2 and set(values) == set(nodes)
          and set(values.values()) <= {"connected", "timeout"}, "Incomplete frontend observations")
    return values


def replica_outcomes(tam, evidence, oam):
    targets = {p["uid"]: p["node"] for p in evidence["originalInventory"]["api"]}
    check(len(set(targets.values())) == len(targets) == 2, "Expected two distinct API nodes")
    attempts = {a["probeId"]: a["outcome"] for a in oam["attempts"]}
    expected = {r["id"]: r["expected"] for r in tam["relations"]}
    results = {node: {} for node in targets.values()}
    seen = set()
    for pair in oam["plan"]:
        node = targets[pair["destination"]["uid"]]
        rid = pair["relationId"]
        outcome = attempts[pair["id"]]
        check((node, rid) not in seen and outcome in ("connected", "timeout"), "Invalid replica evidence")
        seen.add((node, rid))
        if (outcome == "connected") != (expected[rid] == "allow"):
            results[node][rid] = "over-permission" if outcome == "connected" else "under-permission"
    check(len(seen) == 2 * len(expected), "Incomplete replica coverage")
    return results


def snapshot(fixture, state):
    return dict(apiVersion="v1", kind="List", items=[
        obj for file in ("app.yaml", "controls-app.yaml", state + ".yaml")
        for obj in documents(fixture, file)])


def scope_evidence(folder, fixture, name, tam, full):
    from scripts.audit_s2_pair import replay_guard, plan_relations
    path = folder / (name + "-guard")
    old, new = [snapshot(fixture, state) for state in ("baseline", name)]
    for state, expected in (("baseline", old), (name, new)):
        check(read(folder / (name + "-" + state + ".json")) == expected, "Changed scope input")
    check(read(path / "tam.json") == tam and not read(path / "logical-plan.json")["selectedRelations"]
          and not plan_relations(tam, old["items"], new["items"], tam)["selected"], "Expected empty plan")
    e, report = read(path / "evidence.json"), read(path / "report.json")
    mode, missing = replay_guard(tam, old["items"], new["items"], set(), e, require_guard=True)
    check(mode == "emptyScopeChecked" and len(missing) == 3 and not e.get("samples")
          and not report["runtimeExecuted"] and report["summary"]["untested"] == 3
          and report["orchestration"]["exitCode"] == 3, "Invalid scope warning")
    for key, pods in full["originalInventory"].items():
        def ordered(values):
            return sorted((p["uid"], p["node"], p["labels"]) for p in values)
        check(ordered(e["emptyScopeInventory"][key]) == ordered(pods), "Changed scope inventory")
    guard, retry = [read(folder / (name + suffix + ".json")) for suffix in ("-guard-command", "-probe")]
    check(guard["exit"] == 3 and retry["exit"] == 1 and
          guard["start"] < guard["end"] <= retry["start"] < retry["end"], "Invalid retry order")
    return dict(selected=[], missing=missing, exitCode=3, guardSeconds=guard["end"]-guard["start"],
                fullSeconds=retry["end"]-retry["start"])


def stage(folder, fixture, layout, config, name, selected=False):
    state = name if name in EXPECTED else "baseline"
    tam, controls = validate_fixture(fixture, config["expectedNodes"], config["namespace"])
    check(tam == read(folder / "tam.json"), "Wrong TAM")
    e, oam, saved = [read(folder / (n + ".json")) for n in ("evidence", "oam", "report")]
    strategy = "change-aware" if selected else "full-matrix"
    check(e["controlConfig"] == controls and oam["strategy"] == strategy, folder)
    if selected:
        from netpolguard.probe_planner import build_plan
        old, new = [snapshot(fixture, k) for k in ("baseline", name)]
        for k, data in (("baseline", old), (name, new)):
            check(read(folder.parent / (name + "-" + k + ".json")) == data, "Changed policy input")
        plan = build_plan(tam, strategy, old["items"], new["items"], tam, selection_rule="relation-endpoints-v1")
        check(plan == read(folder / "logical-plan.json") and not plan["fallbackReason"]
              and not plan["omittedRelationIds"], "Expected all API relations without fallback")
    placement(e, layout, config["expectedNodes"])
    count = 6 if layout in ("spread-api", "one-api") else 3
    if layout in ("spread-source", "one-source"):
        count = 4
    check(identity(e, tam) == (4 if layout in ("spread-source", "one-source") else 3, count) and verify_pairs(tam, e, oam) == count, folder)
    policies = documents(fixture, "controls-app.yaml") + documents(fixture, state + ".yaml")
    actual = index(e["policySnapshot"]["policies"])
    compare_policy(index(policies), {k: v for k, v in actual.items() if k[0] == config["namespace"]})
    check(oam["config"]["attempts"] == 1 and all(e["effectiveConfig"][k] == v for k, v in oam["config"].items()), folder)
    check(to_oam(tam, e, oam["config"], strategy=strategy) == oam, "Raw data mismatch")
    result = compare(tam, oam)
    check(not result["issues"] and result["summary"]["fullyObservedRelations"] == 3 and
          all(saved[k] == result[k] for k in ("relations", "summary", "exitCode"))
          and saved["orchestration"]["exitCode"] == result["exitCode"], folder)
    observed = {r["relationId"]: r["classification"] for r in result["relations"] if r["classification"] != "match"}
    extra = {}
    if layout == "one-api" and (folder.parent / (name + "-guard")).exists():
        extra["guard"] = scope_evidence(folder.parent, fixture, name, tam, e)
    agrees = observed == EXPECTED[state]
    if layout in ("spread-source", "one-source"):
        by_source = source_outcomes(oam, config["expectedNodes"]["frontend"])
        extra["frontendByNode"] = by_source
        wanted = "timeout" if state == "blocked" else "connected"
        a, b = config["expectedNodes"]["frontend"]
        if layout == "one-source":
            roles = {p["node"]: p["labels"].get(REPLICA_LABEL) for p in e["originalInventory"]["frontend"]}
            check(roles == {a: "a", b: "b"}, "Wrong frontend labels")
        agrees = agrees and by_source == {a: "connected" if layout == "one-source" else wanted, b: wanted}
    if layout in ("spread-api", "one-api"):
        by_node = replica_outcomes(tam, e, oam)
        extra["byNode"] = by_node
        if layout == "one-api":
            a, b = config["expectedNodes"]["api"]
            roles = {p["node"]: p["labels"].get(REPLICA_LABEL) for p in e["originalInventory"]["api"]}
            check(roles == {a: "a", b: "b"}, "Wrong replica identity")
            agrees = agrees and by_node == {a: {}, b: EXPECTED[state]}
        else:
            agrees = agrees and all(v == EXPECTED[state] for v in by_node.values())
    return {**extra, **attempt_counts(e, oam), "run": e["runId"], "startedAt": e["runStartedAt"], "config": e["effectiveConfig"],
            "observed": observed, "expected": EXPECTED[state], "agrees": agrees}, (
                e["originalInventory"], e["controlInventory"])


def audit(fixtures, results):
    manifest = read(fixtures / "manifest.json")
    rows, seen = {}, set()
    layouts = ("same-node", "cross-node")
    if set(manifest) in ({"spread-api"}, {"one-api"}, {"spread-source"}, {"one-source"}):
        layouts = tuple(manifest)
    check(set(manifest) == set(layouts), "Unexpected layouts")
    for layout in layouts:
        folder = fixtures / layout
        config = manifest[layout]
        check(config["namespace"] == "npg-remediation-" + layout and
              list(STAGES) == config["stages"], "Fixture mismatch")
        for key in ("app.yaml", "controls-app.yaml", "tam.yaml", "controls.json", "baseline.yaml", "blocked.yaml", "open.yaml"):
            check(hashlib.sha256((folder / key).read_bytes()).hexdigest() == config["sha256"][key], key)
        rows[layout] = {}
        previous = None
        for name in STAGES:
            row, inventory = stage(results / layout / name, folder, layout, config, name)
            check(row["run"] not in seen, "Repeated run")
            seen.add(row["run"])
            if layout == "one-source" and name in ("blocked", "open") and read(results / "run.json").get("guard"):
                parent = results / layout
                other, original = stage(parent / (name + "-guard"), folder, layout, config, name, selected=True)
                first, second = [read(parent / (name + suffix + ".json")) for suffix in ("-guard-command", "-probe")]
                check(first["exit"] == second["exit"] == 1 and first["start"] < first["end"] <=
                      second["start"] < second["end"], "Invalid paired order")
                check(other["run"] not in seen and original == inventory and other["agrees"]
                      and all(row[k] == other[k] for k in ("config", "observed", "frontendByNode",
                                                           "mainAttempts", "controlAttempts")), "Source pair mismatch")
                seen.add(other["run"])
                row["s2"] = other
            if previous:
                check(previous["startedAt"] < row["startedAt"] and initial == inventory, "Stage order or Pod change")
            else:
                initial = inventory
            if name not in ("blocked", "open"):
                check(row["agrees"], "Unverified baseline or restoration")
            rows[layout][name] = previous = row
    if "one-api" in rows:
        guarded = {k for k, row in rows["one-api"].items() if "guard" in row}
        check(guarded == ({"blocked", "open"} if read(results / "run.json").get("guard") else set()),
              "Incomplete scope comparison")
    ref = rows[layouts[0]]["baseline"]["config"]
    check(all(r["config"] == ref for entries in rows.values() for r in entries.values()), "Mixed settings")
    if "same-node" in rows:
        check(manifest["same-node"]["expectedNodes"]["frontend"] ==
          manifest["cross-node"]["expectedNodes"]["frontend"], "Source worker changed")
    return {"stages": rows, "allMatched": all(r["agrees"] for stages in rows.values() for r in stages.values()),
            **{key: sum(r[key] for stages in rows.values() for r in stages.values())
               for key in ("mainAttempts", "controlAttempts")}, "diagnosticOnly": True}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixtures", type=Path)
    parser.add_argument("results", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = audit(args.fixtures, args.results)
    with args.output.open("x", encoding="utf8") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
