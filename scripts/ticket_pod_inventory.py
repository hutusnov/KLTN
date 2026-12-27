"""Reconstruct separate application, helper, infrastructure and transient Pod counts."""
import csv
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from scripts.ticket_archive_index import DOCS, check, read, unpack
from scripts.ticket_pending import SUPPORT
from scripts.run_ticket_slice import NS, inputs


def final_pods(text):
    result = {}
    for line in text.splitlines()[1:]:
        ns, name, ready, state, *_ = line.split()
        a, b = map(int, ready.split("/"))
        check(ns in (NS, "kube-system", "local-path-storage") and a == b > 0 and state == "Running", line)
        check((ns, name) not in result, "Repeated Pod")
        result[ns, name] = b
    return result


def summarize(folder):
    root = folder / "trial"
    run = read(root / "run.json")
    opened = read(root / "opened.json")
    check(opened == inputs(run["case"])["opened"], "Manifest")
    pods = final_pods((folder / "pods.txt").read_text(encoding="utf8"))
    app, helper, labels = [], [], []
    for d in opened["items"]:
        if d["kind"] != "Deployment":
            continue
        name = d["metadata"]["name"]
        spec = d["spec"]["template"]
        check(d["spec"]["replicas"] == 1 and d["metadata"]["namespace"] == NS, name)
        pod, = [p for n, p in pods if n == NS and p.rsplit("-", 2)[0] == name]
        check(len(spec["spec"]["containers"]) == pods[NS, pod], "Container count")
        if name in SUPPORT:
            helper.append(pod)
        else:
            app.append(pod)
            labels.append(spec["metadata"]["labels"])
    check(len(helper) == 3 and len(set(app + helper)) == sum(ns == NS for ns, _ in pods), "Extra or missing Pod")
    services = [s for s in opened["items"] if s["kind"] == "Service"]
    backed = 0
    for s in services:
        selector = s["spec"]["selector"]
        check(selector and s["metadata"]["namespace"] == NS, "Service")
        backed += any(selector.items() <= lab.items() for lab in labels)
    infra = [count for (ns, _), count in pods.items() if ns != NS]
    row = dict(case=run["case"], first=run["first"], artifact=folder.name, services=len(services),
               matchingServices=backed, applicationPods=len(app), applicationContainers=sum(pods[NS, p] for p in app),
               helperPods=len(helper), helperContainers=sum(pods[NS, p] for p in helper),
               systemPods=len(infra), systemContainers=sum(infra), relations=len(read(root / "tam.json")["relations"]))
    seen = set()
    for stage in ("open", "baseline", "reference", "selected", "restore"):
        ev = read(root / stage / "synthetic/evidence.json")
        clean = ev["cleanup"]
        names = {item["name"] for item in clean}
        check(len(names) == len(clean) == ev["safetyBudget"]["probePods"] > 0
              and all(item["namespace"] == NS and item["deleted"] for item in clean)
              and not names & seen and not names.intersection(app + helper), stage)
        seen.update(names)
        row[stage + "ProbePods"] = len(names)
    return row


def inventory(archives):
    digests = {r["artifact"]: r["sha256"] for r in read(DOCS / "ticket-groups-artifacts.json") if r["openExecuted"]}
    for pair in read(DOCS / "ticket-group-order.json")["pairs"]:
        for key, value in zip(pair["artifacts"], pair["sha256"], strict=True):
            check(key not in digests, "Repeated artifact")
            digests[key] = value
    check(len(digests) == 18, "Missing groups")
    with TemporaryDirectory() as tmp:
        for key, digest in sorted(digests.items()):
            folder = Path(tmp) / key
            unpack(archives / ("NetPolGuard-" + key + ".zip"), folder, digest)
            yield summarize(folder)


if __name__ == "__main__":
    archives, output = map(Path, sys.argv[1:])
    records = list(inventory(archives))
    with output.open("x", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
