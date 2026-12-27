"""Run one paired block on a preconfigured, isolated, single-node kind lab."""
import argparse
import json
import concurrent.futures
import subprocess
import sys
import time
from pathlib import Path

from netpolguard.mutations.corpus import resource_key
from scripts.audit_s2_pair import audit, measure, compare_policies, index
from scripts.prepare_s2 import (CONFIG, FULL, S2, RULE, PROFILES, TICKET, TICKET_PROFILES, build_plan, check,
                                export, prepare, read, save)


def block_plan(profile):
    if profile != "large":
        return prepare(profile)
    from scripts.prepare_s2 import prepare_sizes
    from scripts.s2_large_plan import LARGE, summarize
    plan = prepare_sizes(profile, LARGE, "medium")
    reference = Path(__file__).resolve().parents[1] / "docs/experiments/s2-large-plan.json"
    check(summarize(plan) == read(reference), "Large plan differs from pinned budget")
    return plan


class Block:
    def __init__(self, plan, dest, context, kubeconfig):
        check(context.startswith("kind-") and context != "kind-", "Explicit kind lab required")
        self.plan, self.dest = plan, dest
        self.flags = ["--context", context, "--kubeconfig", str(kubeconfig.resolve(strict=True))]
        self.tams = {a: v["tam"] for a, v in plan["inputs"].items()}

    def kube(self, *args, body=None):
        cmd = ["kubectl", *self.flags, *args]
        proc = subprocess.run(cmd, input=json.dumps(body) if body else None,
                              text=True, capture_output=True, timeout=90)
        with (self.dest / "operations.jsonl").open("a", encoding="utf8") as log:
            log.write(json.dumps({"at": time.time(), "cmd": cmd, "exit": proc.returncode,
                                  "stderr": proc.stderr, "body": body}) + "\n")
        proc.check_returncode()
        return json.loads(proc.stdout) if args[0] != 'delete' else None

    def preflight(self):
        nodes = self.kube("get", "nodes", "-o", "json")
        check(len(nodes["items"]) == 1, "Single-node lab required")
        save(self.dest / "nodes.json", nodes)
        save(self.dest / "version.json", self.kube("version", "-o", "json"))
        cilium = self.kube("get", "daemonset", "cilium", "-n", "kube-system", "-o", "json")
        save(self.dest / "cilium.json", [c["image"] for c in cilium["spec"]["template"]["spec"]["containers"]])
        for app, data in self.plan["inputs"].items():
            ns = data["controls"]["sentinel"]["namespace"]
            check(ns == "kltn-s4-" + app, ns)
            meta = self.kube("get", "namespace", ns, "-o", "json")["metadata"]
            check(meta.get("labels", {}).get("netpolguard-lab") == "rq-single", "Unmanaged namespace")
            actual = self.kube("get", "deploy", "-n", ns, "-o", "json")["items"]
            def projection(items):
                return {x["metadata"]["name"]: (x["spec"].get("replicas", 1),
                        x["spec"]["template"]["metadata"]["labels"],
                        sorted(c["image"] for c in x["spec"]["template"]["spec"]["containers"]))
                        for x in items if x["kind"] == "Deployment"}
            check(projection(actual) == projection(data["app"]["items"]), "Deployment mismatch: " + ns)
            save(self.dest / (app + "-deployments.json"), projection(actual))
        compare_policies(index(self.plan["before"]), index(self.kube("get", "networkpolicy", "-A", "-o", "json")["items"]))

        if self.plan.get("profile") in (*TICKET_PROFILES, "large"):
            from netpolguard.experiments.runner import concurrent_probe_placement
            apps = [(d["app"]["items"], d["tam"], d["controls"]) for d in self.plan["inputs"].values()]
            placement = concurrent_probe_placement(nodes, self.kube("get", "pods", "-A", "-o", "json"), apps)
            save(self.dest / "preflight-probe-placement.json", placement)
            check(placement["passed"], "Insufficient node capacity for concurrent probes")

    def probe(self, folder, strategy, app):
        src = self.dest / "inputs" / app
        cmd = [sys.executable, "-m", "netpolguard", "probe", *self.flags,
               "--tam", str(src / "tam.json"), "--controls", str(src / "controls.json"),
               "--strategy", strategy, "--attempts", str(CONFIG["attempts"]),
               "--timeout", str(CONFIG["timeoutSeconds"]), "--trial-interval", str(CONFIG["retryIntervalSeconds"]),
               "--wait-timeout", str(CONFIG["readinessTimeoutSeconds"]), "--interval", str(CONFIG["readinessPollSeconds"]),
               "--probe-cpu-limit", CONFIG["probeCpuLimit"], "--allowed-namespaces", "kltn-s4-" + app,
               "--output", str(folder / app)]
        if strategy == S2:
            cmd.extend(["--selection-rule", RULE, "--before", str(self.dest / "before.json"),
                        "--after", str(folder.parent / "after.json"), "--baseline-tam", str(src / "tam.json")])
        start, tick = time.time(), time.monotonic()
        with (folder / (app + ".log")).open("x") as log:
            rc = subprocess.call(cmd, stdout=log, stderr=subprocess.STDOUT)
        save(folder / (app + ".time.json"), {"start": start, "end": time.time(),
             "elapsed": time.monotonic() - tick, "exit": rc, "cmd": cmd})
        check(rc in ((0, 1, 3) if strategy == S2 else (0, 1)), (app, rc))

    def run_strategy(self, folder, strategy):
        folder.mkdir()
        tick = time.monotonic()
        with concurrent.futures.ThreadPoolExecutor(len(self.tams)) as pool:
            jobs = [pool.submit(self.probe, folder, strategy, app) for app in self.tams]
            for job in jobs:
                job.result()
        end = time.monotonic()
        save(folder / "elapsed.json", {"wallSeconds": end - tick,
                                       "startMonotonic": tick, "endMonotonic": end})

    def baseline(self, folder):
        self.run_strategy(folder, FULL)
        for app, tam in self.tams.items():
            labels, _, _ = measure(folder / app, tam, build_plan(tam), self.plan["before"])
            check(set(labels.values()) == {"match"}, "Baseline or restoration failed")

    def trial(self, row):
        case = self.plan["cases"][row["key"]]
        folder = self.dest / ("case%02d" % row["index"])
        folder.mkdir()
        save(folder / "after.json", case["after"])
        save(folder / "order.json", row)
        key = case["resource"]
        old = next(x for x in self.plan["before"] if resource_key(x) == key)
        new = next((x for x in case["after"] if resource_key(x) == key), None)
        kind, ns, name = key.split("/")
        check(kind == "NetworkPolicy" and ns == "kltn-s4-" + case["app"], key)
        try:
            if new is None:
                self.kube("delete", "networkpolicy", name, "-n", ns, "--wait=true")
            else:
                self.kube("apply", "-n", ns, "-f", "-", "-o", "json", body=new)
            for strategy in row["order"]:
                self.run_strategy(folder / strategy, strategy)
        finally:
            self.kube("apply", "-n", ns, "-f", "-", "-o", "json", body=old)
            self.baseline(folder / "restored")
        result = audit(folder, self.plan["before"], self.tams, require_guard=True)
        check(result["attempts"] == case["plannedAttempts"], "Replica counts differ")
        save(folder / "verified.json", result)

    def execute(self, repeat, offset, count):
        size = sum(r["round"] == repeat for r in self.plan["schedule"])
        check(0 <= offset < offset + count <= size, "Invalid block")
        rows = [r for r in self.plan["schedule"] if r["round"] == repeat][offset:offset+count]
        check(len(rows) == count, "Schedule mismatch")
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        export(self.plan, self.dest)
        save(self.dest / "block.json", {"rows": rows, "git": commit, "start": time.time(), "flags": self.flags})
        self.preflight()
        for i in range(3):
            self.baseline(self.dest / f"baseline{i}")
        for row in rows:
            self.trial(row)
        save(self.dest / "complete.json", {"end": time.time(), "pairs": count})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=(*PROFILES, "large"))
    parser.add_argument("destination", type=Path)
    parser.add_argument("--context", required=True)
    parser.add_argument("--kubeconfig", type=Path, required=True)
    parser.add_argument("--round", type=int, required=True)
    parser.add_argument("--offset", type=int, required=True)
    parser.add_argument("--count", type=int, required=True)
    parser.add_argument("--execute-isolated-lab", action="store_true", required=True)
    args = parser.parse_args()
    Block(block_plan(args.profile), args.destination, args.context, args.kubeconfig).execute(
        args.round, args.offset, args.count)
