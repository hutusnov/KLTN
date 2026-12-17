"""Separate pre-policy readiness check on a pre-provisioned isolated kind lab."""
import argparse
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import subprocess

from scripts.prepare_s2 import CONFIG, FULL, SIZES, build_plan, check, digest, load, read, ROOT, save
from scripts.run_s2_block import Block, measure


def prepare_open(profile):
    inputs, before, counts = {}, [], {}
    for app, scale in SIZES[profile].items():
        manifest, tam, controls = load(app, scale)
        ns = "kltn-s4-" + app
        policies = read(ROOT / "extended-candidates-v2" / app / "control-policies.json")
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
        inputs[app] = dict(app=manifest, controls=controls, tam=tam, sentinel=sentinel)
        before.extend(manifest["items"] + [sentinel])
    return dict(inputs=inputs, before=before, counts=counts, profile=profile)


def assess(tam, counts, labels, attempts, inventory):
    expected = {r["id"]: "match" if r["expected"] == "allow" else "over-permission"
                for r in tam["relations"]}
    check(labels == expected, "Expected every application path to connect before policy")
    check(attempts == sum(counts["paths"].values()), "Attempt count mismatch")
    check({k: len(v) for k, v in inventory.items()} == counts["replicas"], "Replica mismatch")


def run(plan, output, context=None, kubeconfig=None):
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
    parser.add_argument("profile", choices=SIZES)
    parser.add_argument("output", type=Path)
    parser.add_argument("--context")
    parser.add_argument("--kubeconfig", type=Path)
    args = parser.parse_args()
    run(prepare_open(args.profile), args.output, args.context, args.kubeconfig)
