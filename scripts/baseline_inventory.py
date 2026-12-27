"""Count observed Pods separately from declared Service objects in baseline snapshots."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from scripts.score_single_node import check, read
from scripts.ticket_pod_inventory import final_pods

DOCS = Path(__file__).resolve().parents[1] / "docs/experiments"
SUPPORT = {"npg-outsider", "npg-sentinel", "npg-witness"}


def count(items, tam, ev):
    check(ev["inventoryStable"] is True and ev["status"] == "complete", "Incomplete snapshot")
    real = [p for group in ev["originalInventory"].values() for p in group] + ev["controlInventory"]
    probes = [p for group in ev["sourceInventory"].values() for p in group]
    ns, = {p["namespace"] for p in real + probes}
    check(len({p["uid"] for p in real + probes}) == len(real + probes), "Duplicate Pod")
    check(all(p["containers"] for p in real + probes), "Missing containers")
    deleted = ev["cleanup"]
    check(len(probes) == ev["safetyBudget"]["probePods"] == len(deleted) and
          {p["name"] for p in probes} == {p["name"] for p in deleted if p["deleted"]}, "Cleanup")
    by_name = {x["metadata"]["name"]: x["spec"] for x in items
               if x["kind"] == "Deployment" and x["metadata"]["namespace"] == ns}
    def owner(p):
        return p["name"].rsplit("-", 2)[0]
    check(Counter(map(owner, real)) == {k: v.get("replicas", 1) for k, v in by_name.items()},
          "Deployment replica mismatch")
    check(SUPPORT <= by_name.keys(), "Missing helper")
    app = [p for p in real if owner(p) not in SUPPORT]
    helpers = [p for p in real if owner(p) in SUPPORT]
    services = [s for s in items if s["kind"] == "Service" and s["metadata"]["namespace"] == ns]
    selectors = [s["spec"]["selector"] for s in services]
    check(services and all(selectors), "Unsupported Service")
    matched = sum(any(sel.items() <= p["labels"].items() for p in app) for sel in selectors)
    result = dict(services=len(services), selectingApp=matched, deployments=len(by_name)-len(SUPPORT),
                  relations=len(tam["relations"]))
    for key, pods in [("application", app), ("support", helpers), ("probe", probes)]:
        result[key] = [len(pods), sum(len(p["containers"]) for p in pods)]
    return result


def run(base):
    rows = []
    for size, folder in [("small", "s2-1612-small-r1"), ("medium", "s2-1712-medium-r1"),
                         ("large", "reduced25-f")]:
        root = base / "tmp" / folder
        manifest = root / ("expected" if size == "medium" else "out") / "before.json"
        items = read(manifest)
        for app in ("teastore", "online-boutique"):
            snapshots = []
            for n in range(3):
                folder_path = root / "out" / f"baseline{n}" / app
                snapshots.append(count(items, read(folder_path / "tam.json"), read(folder_path / "evidence.json")))
            check(snapshots[0] == snapshots[1] == snapshots[2], "Baseline counts changed")
            rows.append(dict(app=app, size=size, source=folder, samples=3, **snapshots[0]))
    for item in read(DOCS / "ticket-scale-archives.json"):
        path = base / item["archive"]
        check(sha256(path.read_bytes()).hexdigest() == item["sha256"], "Train Ticket archive")
        with ZipFile(path) as archive:
            def load(name):
                return json.loads(archive.read("trial/" + name + ".json"))
            r = count(load("before")["items"], load("baseline/synthetic/tam"),
                      load("baseline/synthetic/evidence"))
            infra = [n for (ns, _), n in final_pods(archive.read("pods.txt").decode()).items()
                     if ns in ("kube-system", "local-path-storage")]
            rows.append(dict(app="train-ticket", size=item["case"], source=path.name,
                             samples=1, system=[len(infra), sum(infra)], **r))
    return rows


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1])), indent=2))
