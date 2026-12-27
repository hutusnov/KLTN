"""Separate pre-policy readiness check on a pre-provisioned isolated kind lab."""
import argparse
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import subprocess
import time

from scripts.audit_scale_policies import compare as compare_policies, index

from scripts.prepare_s2 import CONFIG, FULL, SIZES, TICKET, build_plan, check, digest, load, read, ROOT, save
from scripts.run_s2_block import Block, measure
from scripts.benchmark_ports import audit as audit_ports


def prepare_open(profile):
    inputs, before, counts = {}, [], {}
    sizes = {TICKET: 1} if profile == TICKET else SIZES[profile]
    for app, scale in sizes.items():
        manifest, tam, controls = load(app, scale)
        ns = "kltn-s4-" + app
        directory = (ROOT / "applications/train-ticket/generated" if app == TICKET
                     else ROOT / "extended-candidates-v2" / app)
        policies = read(directory / "control-policies.json")
        sentinel, = [p for p in policies["items"] if p["metadata"]["name"] == "npg-sentinel-ingress"]
        check(sentinel["metadata"]["namespace"] == ns and sentinel["spec"]["policyTypes"] == ["Ingress"]
              and sentinel["spec"]["podSelector"] == {"matchLabels": {"npg-helper": "npg-sentinel"}}, app)
        check(all(x["kind"] in ("Deployment", "Service", "ServiceAccount") and
                  x["metadata"]["namespace"] == ns for x in manifest["items"]), app)
        check(controls["sentinel"]["namespace"] == ns and
              controls["sentinel"]["podSelector"] == sentinel["spec"]["podSelector"]["matchLabels"]
              and controls["ports"]["TCP"] == {"allow": 8090, "deny": 8091}
              and sentinel["spec"]["ingress"] == [{"ports": [{"port": 8090, "protocol": "TCP"}]}],
              "Unexpected sentinel controls")
        deployments = {x["metadata"]["name"]: x["spec"] for x in manifest["items"] if x["kind"] == "Deployment"}
        selected = [name for name, spec in deployments.items()
                    if spec["template"]["metadata"]["labels"].get("npg-helper") == "npg-sentinel"]
        check(selected == ["npg-sentinel"], selected)
        check(all(w["namespace"] == ns and w["name"] not in selected for w in tam["workloads"]),
              "Unexpected TAM endpoint")
        replicas = {w["id"]: deployments[w["name"]].get("replicas", 1) for w in tam["workloads"]}
        paths = Counter()
        for relation in tam["relations"]:
            check(relation["protocol"] == "TCP", relation["id"])
            paths[relation["expected"]] += replicas[relation["source"]] * replicas[relation["destination"]]
        counts[app] = dict(replicas=replicas, paths=dict(paths), relations=dict(
            Counter(r["expected"] for r in tam["relations"])))
        inputs[app] = dict(app=manifest, controls=controls, tam=tam, sentinel=sentinel,
                           ports=audit_ports(manifest, tam))
        before.extend(manifest["items"] + [sentinel])
    return dict(inputs=inputs, before=before, counts=counts, profile=profile)


def assess(tam, counts, labels, attempts, inventory):
    expected = {r["id"]: "match" if r["expected"] == "allow" else "over-permission"
                for r in tam["relations"]}
    check(labels == expected, "Expected every application path to connect before policy")
    check(attempts == sum(counts["paths"].values()), "Attempt count mismatch")
    check({k: len(v) for k, v in inventory.items()} == counts["replicas"], "Replica mismatch")


def ready(items, expected):
    actual = {x["metadata"]["name"]: x for x in items}
    check(len(actual) == len(items) and actual.keys() == expected.keys(), "Unexpected Deployment set")
    for name, (uid, count) in expected.items():
        dep = actual[name]
        meta, status = dep["metadata"], dep.get("status", {})
        check(meta["uid"] == uid and dep["spec"].get("replicas", 1) == count
              and not meta.get("deletionTimestamp"), "Deployment changed")
        if status.get("observedGeneration", 0) < meta["generation"] or any(
                status.get(k, 0) != count for k in
                ("replicas", "updatedReplicas", "readyReplicas", "availableReplicas")):
            return False
    return True


def deploy_fresh(block, timeout=600):
    """Create only in empty, pre-marked namespaces. Never apply over an existing workload."""
    nodes = block.kube("get", "nodes", "-o", "json")["items"]
    check(len(nodes) == 1, "Single-node lab required")
    block.kube("get", "daemonset", "cilium", "-n", "kube-system", "-o", "json")
    compare_policies(index(block.plan["before"]), index(
        block.kube("get", "networkpolicy", "-A", "-o", "json")["items"]))
    namespaces = {}
    for app in block.plan["inputs"]:
        ns = "kltn-s4-" + app
        meta = block.kube("get", "namespace", ns, "-o", "json")["metadata"]
        check(meta.get("labels", {}).get("netpolguard-lab") == "rq-single"
              and not meta.get("deletionTimestamp"), "Unmanaged namespace")
        namespaces[ns] = meta["uid"]
        existing = block.kube("get", "pods,deploy,rs,svc,sts,ds,jobs,cronjobs,sa", "-n", ns,
                              "-o", "json")["items"]
        check(all(x["kind"] == "ServiceAccount" and x["metadata"]["name"] == "default"
                  for x in existing), "Expected a fresh namespace")
    if block.plan.get("profile") == TICKET:
        from netpolguard.experiments.runner import resource_preflight
        data = block.plan["inputs"][TICKET]
        profile = read(ROOT / "applications/train-ticket/generated/profile.json")
        capacity = resource_preflight({"items": nodes}, block.kube("get", "pods", "-A", "-o", "json"),
                                      data["app"]["items"], data["tam"], profile["minimumHeadroomMi"],
                                      controls=data["controls"])
        save(block.dest / "preflight-resources.json", capacity)
        check(capacity["passed"], "Insufficient capacity for Train Ticket and full-matrix probes")
    expected, observations = {}, {}
    record = dict(namespaces=namespaces, complete=False, startUTC=datetime.now(timezone.utc).isoformat(),
                  timeoutSeconds=timeout, deployments=expected, observedReadySeconds=observations)
    started = time.monotonic()
    try:
        for app, data in block.plan["inputs"].items():
            ns = "kltn-s4-" + app
            objects = sorted(data["app"]["items"], key=lambda x: x["kind"] != "ServiceAccount")
            expected[ns] = {}
            for obj in objects:
                check(time.monotonic() - started < timeout, "Deployment timeout")
                created = block.kube("create", "-n", ns, "-f", "-", "-o", "json", body=obj)
                meta = created["metadata"]
                check(meta["namespace"] == ns and meta["name"] == obj["metadata"]["name"]
                      and created["kind"] == obj["kind"], "Unexpected create response")
                if obj["kind"] == "Deployment":
                    expected[ns][meta["name"]] = (meta["uid"], obj["spec"].get("replicas", 1))
            check(expected[ns], "Missing Deployments")
        record["createSeconds"] = time.monotonic() - started
        while True:
            complete = True
            for ns, deployments in expected.items():
                meta = block.kube("get", "namespace", ns, "-o", "json")["metadata"]
                check(meta["uid"] == namespaces[ns] and not meta.get("deletionTimestamp"), "Namespace changed")
                items = block.kube("get", "deploy", "-n", ns, "-o", "json")["items"]
                if ready(items, deployments):
                    observations.setdefault(ns, time.monotonic() - started)
                else:
                    complete = False
            elapsed = time.monotonic() - started
            check(elapsed <= timeout, "Deployment timeout")
            if complete:
                record.update(complete=True, deploymentSeconds=elapsed)
                break
            time.sleep(2)
    finally:
        record.update(endUTC=datetime.now(timezone.utc).isoformat(), elapsedSeconds=time.monotonic() - started)
        save(block.dest / "deployment.json", record)


def run(plan, output, context=None, kubeconfig=None, *, fresh=False):
    check(not fresh or context, "Fresh deployment requires explicit lab")
    check(bool(context) == bool(kubeconfig), "Provide both context and kubeconfig or neither")
    output.mkdir()
    for app, data in plan["inputs"].items():
        folder = output / "inputs" / app
        folder.mkdir(parents=True)
        for key, value in data.items():
            save(folder / (key + ".json"), value)
    save(output / "plan.json", dict(profile=plan["profile"], counts=plan["counts"], config=CONFIG,
                                    inputDigest=digest(plan["inputs"]), runtimeExecuted=False))
    if not context:
        return
    block = Block(plan, output, context, kubeconfig)
    save(output / "start.json", dict(startedAt=datetime.now(timezone.utc).isoformat(),
        commit=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT.parent, text=True).strip()))
    if fresh:
        deploy_fresh(block)
    block.preflight()
    target = output / "pre-policy"
    block.run_strategy(target, FULL)
    for app, tam in block.tams.items():
        labels, attempts, snapshot = measure(target / app, tam, build_plan(tam), plan["before"])
        assess(tam, plan["counts"][app], labels, attempts, snapshot["originalInventory"])
    save(output / "pre-policy.json", dict(runtimeExecuted=True, allPathsConnected=True,
        baselineAccepted=False, finishedAt=datetime.now(timezone.utc).isoformat()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=(*SIZES, TICKET))
    parser.add_argument("output", type=Path)
    parser.add_argument("--context")
    parser.add_argument("--kubeconfig", type=Path)
    parser.add_argument("--deploy-fresh", action="store_true")
    args = parser.parse_args()
    run(prepare_open(args.profile), args.output, args.context, args.kubeconfig, fresh=args.deploy_fresh)
