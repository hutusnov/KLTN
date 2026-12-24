"""Rebuild Train Ticket slice results from the two extracted trial folders."""
from pathlib import Path
import sys

from scripts.replay_synthetic_lab import replay
from scripts.run_ticket_slice import PLACEMENT, PlacementTrial, CONFIG, WEB, FARES, check, inputs, read, save


def audit(root, case, *, scale_repeat=False):
    if scale_repeat:
        from scripts.ticket_scale import SIZES
        check(case in SIZES, "Expected dashboard scale case")
    run = read(root / "run.json")
    check(run["case"] == case and run["config"] == CONFIG, case)
    cluster = read(root / "cluster.json")
    version = cluster["server"]["serverVersion"]["gitVersion"]
    image = cluster["cilium"]["spec"]["template"]["spec"]["containers"][0]["image"]
    nodes = cluster["nodes"]["items"]
    if case in PLACEMENT:
        check(sorted(n["metadata"]["name"] for n in nodes) == sorted(PlacementTrial.expected_nodes)
              and cluster["cilium"]["status"]["numberReady"] == 4, "Placement cluster")
    else:
        check(len(nodes) == 1, "Single node expected")
    check(version == "v1.33.0" and ":v1.18.3@" in image, image)
    result = replay(root, "single", "ticket-" + case)
    expected_drift = {k: v for k, v in inputs(case)["static_labels"].items() if v != "match"}
    if not scale_repeat:
        check(not result["staticVsFull"] and result["referenceDrift"] == result["selectedDrift"]
              and result["referenceDrift"] == expected_drift, "Unexpected drift")
    files = inputs(case)
    replicas = {x["metadata"]["name"]: x["spec"]["replicas"] for x in files["before"]["items"]
                if x["kind"] == "Deployment"}
    attempts = {r["id"]: replicas[r["source"]] * replicas[r["destination"]] for r in files["tam"]["relations"]}
    stages = {}
    end = 0
    first = run.get("first", "reference")
    check(first in ("reference", "selected"), "Bad order")
    order = ("reference", "selected") if first == "reference" else ("selected", "reference")
    for stage in ("open", "baseline", *order, "restore"):
        folder = root / stage
        time = read(folder / "synthetic.time.json")
        ev = read(folder / "synthetic/evidence.json")
        check(end <= time["start"] < time["end"], "Stage order")
        end = time["end"]
        check(all(x["deleted"] for x in ev["cleanup"]) and len(ev["cleanup"]) ==
              ev["safetyBudget"]["probePods"] > 0, "Cleanup")
        scope = files["plan"]["selected"] if stage == "selected" else attempts
        check(len(ev["samples"]) == sum(attempts[rid] for rid in scope), stage)
        expected = 0
        if stage in ("reference", "selected"):
            expected = (3 if stage == "selected" else 0) if case in ("equivalent-peer", "price-equivalent") else 1
        if scale_repeat and stage in ("reference", "selected"):
            # measure() already checked the command exit against recomputed observations.
            expected = 1 if result[stage + "Drift"] else (3 if stage == "selected" else 0)
        check(time["exit"] == expected, stage)
        stages[stage] = dict(seconds=time["elapsed"], exitCode=time["exit"],
                             attempts=len(ev["samples"]), probePods=len(ev["cleanup"]))
    return dict(**run, kubernetes=version, cilium=image, stages=stages,
                selected=inputs(case)["plan"]["selected"], comparison=result)


if __name__ == "__main__":
    *roots, out = map(Path, sys.argv[1:])
    cases = ["price-wide"] if len(roots) == 1 else list(FARES) if roots and read(roots[0] / "run.json")["case"] in FARES else list(WEB) if len(roots) == 3 else ["config", "station"]
    result = {name: audit(root, name) for name, root in zip(cases, roots, strict=True)}
    check(len({v["commit"] for v in result.values()}) == 1, "Commit mismatch")
    save(out, result)
