"""Reconstruct expected probe placement from original Pod observations and selected TAM."""
from collections import Counter
from pathlib import Path
import sys

from netpolguard.oam import tam_digest
from scripts.prepare_s2 import check, read, save
from scripts import audit_multinode, s2_decisions

RUNS = ("50577083125", "50627749355", "50629282661", "50630682402")


def reconcile(expected, probes, mapping, cleanup):
    links = {(m["namespace"], m["probeName"]): m["originalUID"] for m in mapping}
    check(len(links) == len(mapping) == len(expected) and set(links.values()) == set(expected),
          "Missing or duplicate source mapping")
    observed = {(p["namespace"], p["name"]): (k, p["namespace"], p["node"])
                for k, pods in probes.items() for p in pods}
    check(sum(map(len, probes.values())) == len(observed) and
          observed == {key: expected[uid] for key, uid in links.items()}, "Probe placement mismatch")
    check(len(cleanup) == len(links) and {(p["namespace"], p["name"]) for p in cleanup
          if p["deleted"] is True} == set(links), "Incomplete cleanup")
    return Counter(node for _, _, node in observed.values())


def inspect(folder, seen):
    e, tam = (read(folder / name) for name in ("evidence.json", "tam.json"))
    return inspect_data(e, tam, seen)


def inspect_data(e, tam, seen):
    check(e["runId"] not in seen and e["selection"]["tamSha256"] == tam_digest(tam), "Repeated run or TAM")
    seen.add(e["runId"])
    ids = e["selection"]["relationIds"]
    if not ids:
        check(e["status"] == "not-run" and e["reason"] == "empty-logical-plan"
              and not any(e.get(k) for k in ("sourceMapping", "sourceInventory", "cleanup")), "Unexpected probes")
        return Counter()
    check(e["status"] == "complete" and e["inventoryStable"] is True, "Unstable run")
    resources = e["probeResources"]
    check((resources["cpuRequest"], resources["memoryRequest"]) == ("5m", "16Mi"), "Resource request")
    sources = {r["id"]: r["source"] for r in tam["relations"]}
    check(len(set(ids)) == len(ids) and set(ids) <= sources.keys(), "Invalid selection")
    if e["selection"]["strategy"] == "full-matrix":
        check(set(ids) == sources.keys(), "Incomplete reference")
    needed = {sources[i] for i in ids} | {e["controlConfig"]["listenerSource"]}
    originals = e["originalInventory"]
    check(all(originals[k] for k in needed), "Missing source")
    expected = {p["uid"]: (k, p["namespace"], p["node"]) for k in needed for p in originals[k]}
    check(len(expected) == sum(len(originals[k]) for k in needed) == e["safetyBudget"]["probePods"],
          "Unexpected source count")
    return reconcile(expected, e["sourceInventory"], e["sourceMapping"], e["cleanup"])


def audit(parent, small, medium):
    seen, kind, ec2 = set(), {}, {}
    for run in RUNS:
        root = parent / ("multinode-" + run) / "trial"
        result = audit_multinode.audit(root / "inputs", root)
        check(result["allMatched"], run)
        for layout, stages in result["stages"].items():
            counts = Counter()
            for name in stages:
                counts.update(inspect(root / layout / name, seen))
            kind[run + "/" + layout] = dict(stages=len(stages), probesByNode=dict(counts))
    for profile, roots, rounds in (("small", small, 5), ("medium", medium, 1)):
        pairs = s2_decisions.audit(roots, rounds)["pairs"]
        totals = Counter()
        for root in roots:
            for row in read(root / "block.json")["rows"]:
                path = root / ("case%02d" % row["index"])
                if not (path / "verified.json").exists():
                    continue
                for strategy in ("full-matrix", "change-aware"):
                    for app in ("teastore", "online-boutique"):
                        counts = inspect(path / strategy / app, seen)
                        active = strategy == "full-matrix" or row["key"].startswith(app + "/")
                        check(len(counts) == int(active), "Unexpected active nodes")
                        totals[strategy] += sum(counts.values())
        ec2[profile] = dict(pairs=pairs, probes=dict(totals))
    check(len(seen) == 25 + 108 * 4, "Incomplete history")
    return dict(runtimeExecuted=False, uniqueReports=len(seen), kind=kind, ec2=ec2)


if __name__ == "__main__":
    parent, output, *roots = sys.argv[1:]
    split = roots.index("--medium")
    save(Path(output), audit(Path(parent), list(map(Path, roots[:split])), list(map(Path, roots[split+1:]))))
