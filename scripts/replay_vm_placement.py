"""Reconstruct a VM placement trial from the original five probes and node inventories."""

from pathlib import Path
import json
import sys

from scripts.multinode_apps import other
from scripts.prepare_ticket_workers import prepare
from scripts.replay_synthetic_lab import replay_files
from scripts.replay_ticket_placement import route
from scripts.run_ticket_slice import read, check, CONFIG


def stage_expectation(stage, target, result):
    if stage == "open":
        return 0, "connected"
    check(stage in ("baseline", "restore", "reference", "selected"), "Stage")
    drift = result[stage + "Drift"] if stage in ("reference", "selected") else {}
    allowed = target["expected"] == "allow"
    if target["id"] in drift:
        direction = "under-permission" if allowed else "over-permission"
        check(drift[target["id"]] == direction, "Direction")
        allowed = not allowed
    partial = stage == "selected" and bool(result["untested"])
    return (1 if drift else 3 if partial else 0), "connected" if allowed else "policy-denied"


def verify(folder):
    run = read(folder / "run.json")
    case = run["case"]
    check(run["first"] == "reference" and run["config"] == CONFIG, "Configuration")
    cluster = read(folder / "cluster.json")
    machines = read(folder.parent / "machines.json")
    prepared = prepare(read(folder.parent / "nodes.json"), machines)
    roles = prepared["roles"]
    check(
        prepare(cluster["nodes"], machines)["roles"] == roles == read(folder / "roles.json"),
        "Node replacement",
    )
    check(cluster["cilium"]["status"]["numberReady"] == 4, "Cilium unavailable")
    workers = roles["worker"]
    expanded = False
    if case in prepared["cases"]:
        files = prepared["cases"][case]
        position = case
    else:
        app, layout, *suffix = case.split(":")
        check(not suffix or suffix in (["extra-peer"], ["equivalent-peer"]), "Mutation")
        expanded = bool(suffix)
        check(layout in ("same", "cross"), layout)
        position = "config-" + layout
        files = other(app, [w["hostname"] for w in workers], layout == "cross", mutation=suffix[0] if expanded else "peer-mismatch")
    result = replay_files(folder, files, case)
    expected = {k: v for k, v in files["static_labels"].items() if v != "match"}
    if expanded:
        tracked = "r015" if app == "teastore" else "r017"
        check(tracked in files["plan"]["selected"], "Selected scope")
    else:
        check(result["referenceDrift"] == result["selectedDrift"] == expected, "Detection")
        tracked, = expected
    (target,) = [r for r in files["tam"]["relations"] if r["id"] == tracked]
    routes = {}
    timings = {}
    end = run["started"]
    for stage in ("open", "baseline", "reference", "selected", "restore"):
        stamp = read(folder / stage / "synthetic.time.json")
        check(
            end <= stamp["start"] < stamp["end"]
            and abs(stamp["elapsed"] - (stamp["end"] - stamp["start"])) < 0.1,
            "Timing",
        )
        end = stamp["end"]
        code, outcome = stage_expectation(stage, target, result)
        check(stamp["exit"] == code, "Exit")
        if expanded:
            status = read(folder / stage / "synthetic/report.json")["orchestration"]
            check(status["status"] == "complete" and status["exitCode"] == code, "Report")
        ev = read(folder / stage / "synthetic/evidence.json")
        check(
            all(x["deleted"] for x in ev["cleanup"])
            and len(ev["cleanup"]) == ev["safetyBudget"]["probePods"] > 0,
            "Cleanup",
        )
        routes[stage] = route(
            ev,
            position,
            stage,
            nodes=[w["node"] for w in workers[:2]],
            src=target["source"],
            dst=target["destination"],
            port=target["port"], expected_outcome=outcome,
        )
        timings[stage] = dict(
            seconds=stamp["elapsed"], probes=len(ev["samples"]), pods=len(ev["cleanup"])
        )
    for name in ("source", "destination", "probe"):
        check(len({r[name] for r in routes.values()}) == (5 if name == "probe" else 1), name)
    return dict(
        case=case,
        commit=run["commit"],
        started=run["started"],
        stages=timings,
        target=target,
        routes=routes,
        result=result,
        kubernetes=cluster["server"]["serverVersion"]["gitVersion"],
        cilium=cluster["cilium"]["spec"]["template"]["spec"]["containers"][0]["image"],
    )


if __name__ == "__main__":
    print(json.dumps(verify(Path(sys.argv[1])), indent=2))
