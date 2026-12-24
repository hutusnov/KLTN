"""One synthetic trial on a disposable kind cluster. No cluster access by default."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time

from scripts.audit_s2_pair import CONFIG, FULL, RULE, S2, build_plan, check, differences, index, measure
from scripts.prepare_s2 import read, save
from scripts.s2_endpoint_identity import endpoints
from scripts.synthetic_lab import generate

CONTEXT = "kind-npg-synthetic"


def steps(files):
    before, after = [files[k]["items"] for k in ("before", "after")]
    plan = build_plan(files["tam"], S2, before, after, files["tam"], selection_rule=RULE)
    check(sorted(r["relationId"] for r in plan["selectedRelations"]) == files["plan"]["selected"],
          "S2 selection changed")
    check(plan["fallbackReason"] == files["plan"]["fallbackReason"], "Fallback changed")
    current = {}
    for stage, snapshot, strategy in [("open", "opened", FULL), ("baseline", "before", FULL),
                                      ("reference", "after", FULL), ("selected", "after", S2),
                                      ("restore", "before", FULL)]:
        policies = index(files[snapshot]["items"])
        yield dict(stage=stage, snapshot=snapshot, strategy=strategy,
                   remove=sorted(current.keys() - policies.keys()),
                   tam="open_tam" if stage == "open" else "tam",
                   plan=plan if strategy == S2 else build_plan(files["open_tam" if stage == "open" else "tam"]))
        current = policies


class Trial:
    expected_nodes = ('npg-synthetic-control-plane',)

    def __init__(self, root, files, config):
        self.root, self.files = root, files
        self.flags = ["--context", CONTEXT, "--kubeconfig", str(config)]
        self.spaces = sorted(x["metadata"]["name"] for x in files["opened"]["items"] if x["kind"] == "Namespace")
        self.owned = {}

    def kube(self, *args, body=None):
        deleting = args[0] == "delete"
        cmd = ["kubectl", *self.flags, *args, "-o", "name" if deleting else "json"]
        with (self.root / "commands.jsonl").open("a", encoding="utf8") as log:
            print(json.dumps(dict(time=time.time(), command=cmd, body=body)), file=log)
        proc = subprocess.run(cmd, input=json.dumps(body) if body else None, text=True,
                              capture_output=True, timeout=90)
        check(proc.returncode == 0, proc.stderr)
        return proc.stdout if deleting else json.loads(proc.stdout)

    def preflight(self):
        nodes = self.kube("get", "nodes")
        check(sorted(x["metadata"]["name"] for x in nodes["items"]) == sorted(self.expected_nodes),
              "Unexpected kind lab topology")
        agents = self.kube("get", "daemonset", "cilium", "-n", "kube-system")
        check(agents["status"]["numberReady"] == len(self.expected_nodes), "Cilium not ready")
        check(not self.kube("get", "networkpolicy", "-A")["items"], "Unexpected existing policies")
        existing = {x["metadata"]["name"] for x in self.kube("get", "ns")["items"]}
        check(not existing.intersection(self.spaces), "Lab namespace already exists")
        save(self.root / "cluster.json", dict(nodes=nodes, cilium=agents, server=self.kube("version")))
        for obj in self.files["opened"]["items"]:
            if obj["kind"] == "Namespace":
                ns = self.kube("create", "-f", "-", body=obj)
                self.owned[obj["metadata"]["name"]] = ns["metadata"]["uid"]
                save(self.root / (obj["metadata"]["name"] + ".json"), ns)

    def managed_service(self, obj):
        return False

    def transition(self, step):
        for ns in self.spaces:
            check(self.kube("get", "ns", ns)["metadata"]["uid"] == self.owned[ns], "Namespace replaced")
        if step["stage"] == "selected":
            return
        for ns, name in step["remove"]:
            check(ns in self.spaces, ns)
            self.kube("delete", "networkpolicy", name, "-n", ns, "--ignore-not-found=true")
        for obj in self.files[step["snapshot"]]["items"]:
            meta = obj["metadata"]
            if obj["kind"] == "Service" and self.managed_service(obj):
                continue
            if obj["kind"] == "Namespace":
                if not meta.get("labels"):
                    continue
                patch = json.dumps({"metadata": {"labels": meta["labels"]}})
                self.kube("patch", "namespace", meta["name"], "--type=merge", "-p", patch)
            else:
                check(meta["namespace"] in self.spaces and obj["kind"] in ("Deployment", "NetworkPolicy"), meta)
                self.kube("apply", "-f", "-", body=obj)

    def probe_command(self, step, path):
        strategy = step["strategy"]
        cmd = [sys.executable, "-m", "netpolguard", "probe", *self.flags,
               "--tam", str(self.root / (step["tam"] + ".json")),
               "--controls", str(self.root / "controls.json"), "--strategy", strategy,
               "--allowed-namespaces", *self.spaces, "--output", str(path)]
        for flag, key in [("attempts", "attempts"), ("timeout", "timeoutSeconds"),
                          ("trial-interval", "retryIntervalSeconds"), ("wait-timeout", "readinessTimeoutSeconds"),
                          ("interval", "readinessPollSeconds"), ("probe-cpu-limit", "probeCpuLimit")]:
            cmd.extend(["--" + flag, str(CONFIG[key])])
        if strategy == S2:
            cmd.extend(["--selection-rule", RULE, "--before", str(self.root / "before.json"),
                        "--after", str(self.root / (step.get("declared", "after") + ".json")), "--baseline-tam", str(self.root / "tam.json")])
        return cmd

    def probe(self, step):
        stage = self.root / step["stage"]
        stage.mkdir()
        path = stage / "synthetic"
        strategy = step["strategy"]
        cmd = self.probe_command(step, path)
        save(stage / "command.json", cmd)
        start, tick = time.time(), time.monotonic()
        with (stage / "probe.log").open("x") as log:
            rc = subprocess.call(cmd, stdout=log, stderr=subprocess.STDOUT)
        elapsed = time.monotonic() - tick
        save(stage / "synthetic.time.json", dict(start=start, end=time.time(), elapsed=elapsed, exit=rc, cmd=cmd))
        save(stage / "elapsed.json", dict(wallSeconds=elapsed))
        check(rc in ((0, 1, 3) if strategy == S2 else (0, 1)), stage)
        labels, count, inventory = measure(path, self.files[step["tam"]], step["plan"],
                                           self.files[step["snapshot"]]["items"])
        if inventory:
            inventory["endpointIdentities"] = endpoints(read(path / "evidence.json"))
            check(inventory["controlConfig"] == self.files["controls"], "Controls changed")
            for obj in self.files[step["snapshot"]]["items"]:
                if obj["kind"] == "Namespace":
                    meta = obj["metadata"]
                    actual = inventory["policySnapshot"]["namespaceLabels"][meta["name"]]
                    check(meta.get("labels", {}).items() <= actual.items(), "Unexpected namespace labels")
        if step["stage"] in ("open", "baseline", "restore"):
            check(len(labels) == len(self.files[step["tam"]]["relations"]) and set(labels.values()) == {"match"}, stage)
        return labels, count, inventory

    def execute(self, sequence, *, selected_first=False):
        self.preflight()
        for step in sequence[:2]:
            self.transition(step)
            self.probe(step)
        try:
            self.transition(sequence[2])
            first, second = (3, 2) if selected_first else (2, 3)
            pair = {first: self.probe(sequence[first])}
            self.transition(sequence[3])  # Check namespace ownership without reapplying the mutation.
            pair[second] = self.probe(sequence[second])
            full, n, original = pair[2]
            selected, m, current = pair[3]
            check(current == original if selected else current is None, "Paired inventory changed")
        finally:
            self.transition(sequence[4])
            self.probe(sequence[4])
        predicted = self.files["static_labels"]
        check(predicted.keys() == full.keys(), "Incomplete static comparison")
        mismatch = {rid: dict(predicted=label, observed=full[rid])
                    for rid, label in predicted.items() if label != full[rid]}
        save(self.root / "comparison.json", dict(fullAttempts=n, selectedAttempts=m,
                                                  staticVsFull=mismatch, **differences(full, selected)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("layout", choices=["single", "split"])
    parser.add_argument("case")
    parser.add_argument("output", type=Path)
    parser.add_argument("--execute-kind", type=Path, metavar="KUBECONFIG")
    args = parser.parse_args()
    files = dict(generate(args.layout == "split"))[args.case]
    sequence = list(steps(files))
    args.output.mkdir()
    for name, value in files.items():
        save(args.output / (name + ".json"), value)
    save(args.output / "sequence.json", sequence)
    if args.execute_kind:
        sha = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        save(args.output / "run.json", dict(commit=sha, started=time.time(), config=CONFIG))
        Trial(args.output, files, args.execute_kind.resolve(strict=True)).execute(sequence)
