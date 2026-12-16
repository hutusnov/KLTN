"""Calculate resource requests, not working set or baseline acceptance. Offline only."""
import argparse
import json
from pathlib import Path

from netpolguard.experiments.runner import resource_preflight, validate_bundle
from netpolguard.oam import tam_digest
from scripts.score_single_node import read, check
from scripts.single_node_scale import ROOT, PROFILES, estimate, load

PRIOR = ROOT.parent / "results/s4-train-ticket-20261020-01"


def historical():
    old = read(PRIOR / "preflight-resources.json")
    summary = read(PRIOR / "summary/summary.json")
    check(summary["status"] == "blocked" and not summary["baselineRuns"] and not summary["cases"], PRIOR)
    current = validate_bundle(ROOT / "applications/train-ticket/generated")
    before = read(PRIOR / "inputs/tam.json")
    check(current["app"] == read(PRIOR / "inputs/app.json") and
          current["controls"] == read(PRIOR / "inputs/controls.json"), PRIOR)
    snapshots = []
    for number, resource in [(2, "nodes"), (3, "pods")]:
        item = read(PRIOR / f"raw/commands/{number:06d}.json")
        check(item["exitCode"] == 0 and resource in item["command"], resource)
        snapshots.append(json.loads(item["stdout"]))
    versions = []
    for tam in (before, current["tam"]):
        result = resource_preflight(*snapshots, current["app"]["items"], tam,
                                    old["headroomMi"], controls=current["controls"])
        versions.append(dict(tamSha256=tam_digest(tam), relations=len(tam["relations"]), preflight=result))
    for k, v in old.items():
        if k != "limit":
            check(versions[0]["preflight"][k] == v, k)
    def flows(tam):
        return {(r["source"], r["destination"], r["protocol"], r["port"], r["expected"])
                for r in tam["relations"]}
    previous, proposed = flows(before), flows(current["tam"])
    return dict(originalRecordedVersion=versions[0], currentOnSameCapacity=versions[1],
                addedFlows=[list(x) for x in sorted(proposed-previous)],
                removedFlows=[list(x) for x in sorted(previous-proposed)])


def profiles():
    for app, sizes in PROFILES.items():
        for size in sizes:
            manifest, tam, controls = load(app, size)
            # No allocatable node is assumed. Only request totals are exported.
            demand = resource_preflight({"items": []}, {"items": []}, manifest["items"],
                                        tam, 0, controls=controls)
            cap = dict(systemRequests=[], systemPods=0, allocatable=dict(cpu="0", memory="0Ki", pods="0"))
            row = estimate(app, size, cap)
            check((demand["additionalPods"], demand["probePods"], demand["plannedPodPairs"],
                   demand["requiredAdditionalMi"]) == (row["totalPods"], row["probePods"],
                   row["primaryAttempts"], row["memoryMi"]), (app, size))
            check(demand["requiredAdditionalCpuMilli"] == row["cpuMilli"], (app, size))
            del row["exceeds"]
            yield dict(replicaSetting=size, tamSha256=tam_digest(tam), **row)


def report():
    return dict(runtimeExecuted=False, baselineAcceptedByAudit=False, historical=historical(),
                oneAppWithoutSystemOrHeadroom=list(profiles()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = report()
    with args.output.open("x", encoding="utf8") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
