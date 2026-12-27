"""Supplementary NP-Guard projection with a distinct simulated TeaStore probe Pod."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

import yaml

from scripts.audit_s2_pair import measure, build_plan
from scripts.compare_npguard import permits, project
from scripts.prepare_s2 import check, prepare, read, save

DOCS = Path(__file__).resolve().parents[1] / "docs/experiments"
WORKLOAD = "teastore-recommender"
REL = "teastore/r008"
CONTROL = "teastore/app-teastore-recommender/missing-rule"


def source(docs, evidence):
    dep, = [o for o in docs if o["kind"] == "Deployment" and o["metadata"]["name"] == WORKLOAD]
    ns = dep["metadata"]["namespace"]
    labels = dep["spec"]["template"]["metadata"]["labels"]
    probes, targets = [evidence[k][WORKLOAD] for k in ("sourceInventory", "originalInventory")]
    check(probes and len(probes) == len(targets) and evidence["inventoryStable"], "Inventory")
    for field in ("uid", "ip"):
        check(len({p[field] for p in probes + targets}) == len(probes + targets), field)
    for pod in probes + targets:
        actual = dict(pod["labels"])
        actual.pop("pod-template-hash", None)
        check(pod["namespace"] == ns and actual == labels, "Label mismatch")
    check(all("pod-template-hash" not in json.dumps(o["spec"]) for o in docs
              if o["kind"] == "NetworkPolicy"), "Replica-specific selector")
    return dict(apiVersion="v1", kind="Pod", metadata=dict(name="check-source", namespace=ns, labels=labels),
                spec=dict(containers=[dict(name="source", image="registry.k8s.io/pause:3.10")]))


def analyze(binary, folder, resources):
    folder.mkdir()
    path = folder / "input.yaml"
    path.write_text(yaml.safe_dump_all(resources, sort_keys=False), encoding="utf8")
    proc = subprocess.run([binary, "list", "--dirpath", str(folder), "-o", "json"],
                          capture_output=True, timeout=90)
    (folder / "diagnostic.log").write_bytes(proc.stderr)
    (folder / "connections.json").write_bytes(proc.stdout)
    proc.check_returncode()
    check(not proc.stderr.strip(), "Unexpected diagnostics")
    return json.loads(proc.stdout)


def compare(original, expanded, pod):
    src = pod["metadata"]["namespace"] + "/check-source[Pod]"
    dst = pod["metadata"]["namespace"] + "/" + WORKLOAD + "[Deployment]"
    old = {(r["src"], r["dst"]): r["conn"] for r in original}
    new = {(r["src"], r["dst"]): r["conn"] for r in expanded}
    check(len(old) == len(original) and len(new) == len(expanded), "Duplicate pair")
    check(old == {k: v for k, v in new.items() if src not in k}, "Existing connection changed")
    check(any(k[0] == src for k in new) and any(dst in k for k in new), "Missing endpoint")
    return "match" if permits(new.get((src, dst), "No Connections"), 8080) else "under-permission"


def run(binary, out, roots):
    sha = hashlib.sha256(binary.read_bytes()).hexdigest()
    check(sha == read(DOCS / "npguard-ticket.json")["binarySha256"], "Analyzer changed")
    out.mkdir()
    rows = []
    for scale, blocks in (("small", [roots[0]] * 18),
                          ("medium", [roots[1]] * 6 + [roots[2]] * 4 + [roots[3]] * 4 + [roots[4]] * 4)):
        plan = prepare(scale)
        relation, = [r for r in plan["inputs"]["teastore"]["tam"]["relations"] if r["id"] == "r008"]
        check(relation["source"] == relation["destination"] == WORKLOAD and relation["port"] == 8080
              and relation["protocol"] == "TCP" and relation["expected"] == "allow", "Unexpected TAM")
        for i, root in enumerate(blocks):
            folder = root / f"case{i:02d}"
            row = read(folder / "order.json")
            docs = read(folder / "after.json")
            check(row == plan["schedule"][i] and docs == plan["cases"][row["key"]]["after"], "Wrong slot")
            trial = folder / "full-matrix/teastore"
            ev = read(trial / "evidence.json")
            report = read(trial / "report.json")
            observed, = [x for x in report["relations"] if x["relationId"] == "r008"]
            check(report["runId"] == "run-" + ev["runId"] and ev["status"] == "complete", "Incomplete")
            tam = plan["inputs"]["teastore"]["tam"]
            labels, _, _ = measure(trial, tam, build_plan(tam), docs)
            check(labels["r008"] == observed["classification"], "Replay mismatch")
            pod = source(docs, ev)
            dest = out / f"{scale}-{i:02d}"
            dest.mkdir()
            orig = analyze(binary, dest / "original", docs)
            expanded = analyze(binary, dest / "expanded", [*docs, pod])
            label = compare(orig, expanded, pod)
            check(label == observed["classification"], "Projection differs from measurement")
            rows.append(dict(scale=scale, case=row["key"], runId=ev["runId"], predicted=label,
                             observed=observed["classification"], pairs=len(observed["probes"])))
    plan = prepare("extended-small")
    docs = plan["cases"][CONTROL]["after"]
    pod = source(docs, read(roots[0] / "case00/full-matrix/teastore/evidence.json"))
    orig = analyze(binary, out / "control-original", docs)
    expanded = analyze(binary, out / "control-expanded", [*docs, pod])
    label = compare(orig, expanded, pod)
    check(label == "under-permission" and project(plan["inputs"], orig) == {"teastore/r013": label}, "Control")
    check(len({r["runId"] for r in rows}) == 36, "Repeated run")
    save(out / "summary.json", dict(binarySha256=sha, runtimeExecuted=False, rows=rows,
         staticOnly=dict(case=CONTROL, predicted={REL: label, "teastore/r013": label})))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("roots", type=Path, nargs=5)
    args = parser.parse_args()
    run(args.binary.resolve(), args.out, args.roots)
