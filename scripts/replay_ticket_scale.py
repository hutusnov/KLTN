"""Replay the dashboard scale series from original kind artifacts."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from scripts.ticket_archive_index import unpack
from scripts.ticket_scale import DASHBOARD, SIZES
from scripts.ticket_pod_inventory import final_pods, NS, SUPPORT
from scripts.audit_ticket_slice import audit, read, check, save

ARCHIVES = {
    50: ("50826126451-1", "215e716f1d401fd36aebaf638ff91655f0dd5747781fb924d2b04dff1116cc33"),
    10: ("50819665247-1", "bca4c5ef16e2592318edc0a1a617e5dc3b9b63e173e918d7f3aed23d4879549b"),
    25: ("50819665247-1", "b3c02bb6084e089eea60e7b14ecb48500e96b05812c5972a5b16f0086ebf4c06"),
}


def verify_dashboard(ev, count, stage, *, observe=False):
    sources = {pod["uid"] for pod in ev["originalInventory"][DASHBOARD]}
    mapping = {m["probeName"]: m["originalUID"] for m in ev["sourceMapping"] if m["originalUID"] in sources}
    probes = {p["uid"] for p in ev["sourceInventory"][DASHBOARD] if p["name"] in mapping}
    check(len(sources) == len(mapping) == len(probes) == count and set(mapping.values()) == sources, stage)
    samples = [s for s in ev["samples"] if s["source"] == DASHBOARD
               and s["destination"] == "ts-admin-basic-info-service"]
    outcome = "policy-denied" if stage in ("selected", "reference") else "connected"
    check(len(samples) == count and {s["sourcePod"] for s in samples} == probes
          and (observe or all(s["outcome"] == outcome for s in samples)), stage)
    return sources


def replay(archives):
    results = []
    for size, (run, digest) in sorted(ARCHIVES.items()):
        name = f"scale-{size}"
        path = archives / f"NetPolGuard-ticket-{name}-{run}.zip"
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            unpack(path, folder, digest)
            root = folder / "trial"
            data = audit(root, name)
            check(data["first"] == "reference" and data["comparison"]["referenceDrift"] ==
                  {"r110": "under-permission"}, name)
            node, = read(root / "cluster.json")["nodes"]["items"]
            pods = final_pods((folder / "pods.txt").read_text(encoding="utf8"))
            app = [p for ns, p in pods if ns == NS and p.rsplit("-", 2)[0] not in SUPPORT]
            check(len(app) == size == SIZES[name] and sum(ns == NS for ns, _ in pods) == size + 3, name)
            check(all(v == 1 for v in pods.values()), "Unexpected container count")
            originals = []
            for stage, stats in data["stages"].items():
                ev = read(root / stage / "synthetic/evidence.json")
                originals.append(verify_dashboard(ev, size - 5, stage))
                check(stats["attempts"] == (size - 4 if stage == "selected" else 13 + 4 * (size - 6)), stage)
            check(all(s == originals[0] for s in originals), "Dashboard identity changed")
            full, selected = [data["stages"][k] for k in ("reference", "selected")]
            results.append(dict(**data, archive=path.name, sha256=digest, applicationPods=size,
                                dashboardReplicas=size - 5, helperPods=3, systemPods=len(pods) - size - 3,
                                allocatable=node["status"]["allocatable"],
                                savingPercent=100 * (1 - selected["seconds"] / full["seconds"])))
    return results


if __name__ == "__main__":
    archives, output = map(Path, sys.argv[1:])
    check(not output.exists(), "Fresh output required")
    save(output, replay(archives))
