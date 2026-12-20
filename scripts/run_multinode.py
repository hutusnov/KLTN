"""Run the paired diagnostic only on explicitly provisioned Kubernetes lab namespaces."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time

from scripts.audit_multinode import audit, stage
from scripts.prepare_multinode_fixture import prepare, REPLICA_LABEL
from scripts.score_single_node import check


def run(args):
    check(not args.guard or args.one_api or args.one_source, "Guard requires one-api or one-source")
    out = args.output
    flags = ["--context", args.context, "--kubeconfig", str(args.kubeconfig.resolve(strict=True))]
    check(args.context.strip() and args.execute_isolated_lab, "Explicit lab required")
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    out.mkdir(parents=True, exist_ok=False)
    fixtures = out / "inputs"
    plans = prepare(fixtures, args.worker_a, args.worker_b, args.spread_api, args.one_api, args.spread_source, args.one_source)

    def save(path, data):
        with path.open("x", encoding="utf8") as f:
            json.dump(data, f, indent=2)

    def call(cmd, log, accepted=(0,)):
        start = time.time()
        result = subprocess.run(cmd, text=True, capture_output=True)
        save(log, {"command": cmd, "start": start, "end": time.time(), "exit": result.returncode,
                   "stdout": result.stdout, "stderr": result.stderr})
        check(result.returncode in accepted, log)
        return result

    def get(name, *params):
        return json.loads(call(["kubectl", *flags, *params, "-o", "json"], out / (name + ".json")).stdout)

    save(out / "run.json", {"commit": commit, "start": time.time(), "context": args.context, "guard": args.guard})
    get("version", "version")
    nodes = get("nodes", "get", "nodes")["items"]
    for name in (args.worker_a, args.worker_b):
        matches = [n for n in nodes if n["metadata"]["name"] == name]
        check(len(matches) == 1, name)
        labels = matches[0]["metadata"]["labels"]
        check(labels.get("kubernetes.io/hostname") == name and not any(
            "node-role.kubernetes.io/" + role in labels for role in ("control-plane", "master")), name)
        check(any(c["type"] == "Ready" and c["status"] == "True" for c in matches[0]["status"]["conditions"]), name)
    get("cilium", "get", "daemonset", "cilium", "-n", "kube-system")
    for layout, plan in plans.items():
        ns = plan["namespace"]
        metadata = get(layout + "-ns", "get", "namespace", ns)["metadata"]
        check(metadata["name"] == ns and metadata.get("labels", {}).get("netpolguard.io/purpose")
              == "remediation-sandbox", "Lab namespace required")

    if args.one_api or args.one_source:
        unit = "frontend" if args.one_source else "api"
        ns = plans["one-source" if args.one_source else "one-api"]["namespace"]
        call(["kubectl", *flags, "-n", ns, "rollout", "status", "deployment/" + unit, "--timeout=240s"],
             out / (unit + "-ready.json"))
        pods = get(unit + "-pods", "-n", ns, "get", "pods", "-l", "app=" + unit)["items"]
        check(len(pods) == 2, "Unexpected replica count")
        for worker, label in ((args.worker_a, "a"), (args.worker_b, "b")):
            pod, = [p for p in pods if p["spec"]["nodeName"] == worker]
            call(["kubectl", *flags, "-n", ns, "label", "pod", pod["metadata"]["name"],
                  REPLICA_LABEL + "=" + label, "--resource-version=" + pod["metadata"]["resourceVersion"]],
                 out / ("label-" + label + ".json"))

    for layout, plan in plans.items():
        execute_layout(out, fixtures / layout, layout, plan, flags, call, guard=args.guard)
    result = audit(fixtures, out)
    save(out / "summary.json", result)
    return result


def execute_layout(out, fixture, layout, plan, flags, call, guard=False):
    folder = out / layout
    folder.mkdir()
    ns = plan["namespace"]

    def apply(name, policy):
        call(["kubectl", *flags, "-n", ns, "apply", "-f", str(fixture / (policy + ".yaml"))],
             folder / (name + "-apply.json"))

    def measure(name):
        cmd = [sys.executable, "-m", "netpolguard", "probe", *flags,
               "--tam", str(fixture / "tam.yaml"), "--controls", str(fixture / "controls.json"),
               "--allowed-namespaces", ns, "--strategy", "full-matrix", "--attempts", "1",
               "--timeout", "2", "--wait-timeout", "240", "--interval", "2", "--trial-interval", "0.2",
               "--probe-cpu-limit", "100m", "--output", str(folder / name)]
        if guard and name in ("blocked", "open"):
            from scripts.audit_multinode import snapshot
            paths = []
            for state in ("baseline", name):
                path = folder / (name + "-" + state + ".json")
                path.write_text(json.dumps(snapshot(fixture, state)), encoding="utf8")
                paths.append(str(path))
            first = list(cmd)
            first[first.index("full-matrix")] = "change-aware"
            first[-1] = str(folder / (name + "-guard"))
            first.extend(["--selection-rule", "relation-endpoints-v1", "--check-empty-scope",
                          "--baseline-tam", str(fixture / "tam.yaml"), "--before", paths[0], "--after", paths[1]])
            call(first, folder / (name + "-guard-command.json"), (1,) if layout == "one-source" else (3,))
        rc = call(cmd, folder / (name + "-probe.json"), (0, 1)).returncode
        row, _ = stage(folder / name, fixture, layout, plan, name)
        check(rc == int(bool(row["observed"])), "CLI verdict mismatch")
        if name not in ("blocked", "open"):
            check(row["agrees"], "Baseline failed")

    measure("baseline")
    for case in ("blocked", "open"):
        try:
            apply(case, case)
            measure(case)
        finally:
            apply("restored-" + case, "baseline")
            measure("restored-" + case)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("context", "worker-a", "worker-b"):
        parser.add_argument("--" + option, required=True)
    parser.add_argument("--guard", action="store_true")
    parser.add_argument("--spread-source", action="store_true")
    parser.add_argument("--one-api", action="store_true")
    parser.add_argument("--spread-api", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--kubeconfig", type=Path, required=True)
    parser.add_argument("--execute-isolated-lab", action="store_true", required=True)
    parser.add_argument("--one-source", action="store_true")
    result = run(parser.parse_args())
    print(json.dumps(result, indent=2))
    sys.exit(0 if result["allMatched"] else 1)
