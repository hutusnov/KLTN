"""Replay dashboard replications, keeping order strata and discordant outcomes."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from math import isfinite

from scripts.replay_ticket_scale import SIZES, audit, check, read, save, unpack, verify_dashboard
from scripts.ticket_pod_inventory import NS, SUPPORT, final_pods


def one(folder, case, first):
    root = folder / "trial"
    data = audit(root, case, scale_repeat=True)
    check(data["first"] == first, "Order mismatch")
    size = SIZES[case]
    pods = final_pods((folder / "pods.txt").read_text(encoding="utf8"))
    check(sum(ns == NS and p.rsplit("-", 2)[0] not in SUPPORT for ns, p in pods) == size
          and sum(ns == NS for ns, _ in pods) == size + 3, "Pod count")
    runs, identities = [], []
    for stage, stats in data["stages"].items():
        ev = read(root / stage / "synthetic/evidence.json")
        runs.append(ev["runId"])
        identities.append(verify_dashboard(ev, size - 5, stage, observe=stage in ("reference", "selected")))
        check(stats["attempts"] == (size - 4 if stage == "selected" else 13 + 4 * (size - 6)), stage)
        check(isfinite(stats["seconds"]) and stats["seconds"] > 0, "Invalid duration")
    check(all(v == identities[0] for v in identities), "Dashboard changed")
    node, = read(root / "cluster.json")["nodes"]["items"]
    return dict(data, runIds=runs, applicationPods=size, allocatable=node["status"]["allocatable"])


def aggregate(rows):
    seen = set()
    groups = {case: {"reference": [], "selected": []} for case in SIZES}
    check(len({(r["commit"], r["kubernetes"], r["cilium"]) for r in rows}) == 1, "Mixed series")
    capacities = {}
    for row in rows:
        check(capacities.setdefault(row["case"], row["allocatable"]) == row["allocatable"],
              "Changed node capacity within scale")
        ids = row["runIds"]
        check(len(ids) == len(set(ids)) == 5 and all(ids) and not seen.intersection(ids), "Duplicate run")
        seen.update(ids)
        f, s = (row["stages"][k]["seconds"] for k in ("reference", "selected"))
        groups[row["case"]][row["first"]].append(dict(archive=row["archive"],
            reductionPct=100 * (1 - s / f), comparison=row["comparison"]))
    counts = [len(v) for g in groups.values() for v in g.values()]
    return dict(balanced=len(set(counts)) == 1, byFirst=groups, trials=rows)


def series(trials):
    check(bool(trials), "Empty manifest")
    ids = [uid for row in trials for uid in row["runIds"]]
    check(len(set(ids)) == len(ids), "Repeated observation across series")
    return {rev: aggregate([r for r in trials if r["commit"] == rev])
            for rev in sorted({r["commit"] for r in trials})}


if __name__ == "__main__":
    manifest, out = map(Path, sys.argv[1:])
    trials = []
    for item in read(manifest):
        with TemporaryDirectory() as tmp:
            unpack(manifest.parent / item["archive"], Path(tmp), item["sha256"])
            trial = one(Path(tmp), item["case"], item["first"])
            trials.append(dict(trial, archive=item["archive"], sha256=item["sha256"]))
    save(out, series(trials))
