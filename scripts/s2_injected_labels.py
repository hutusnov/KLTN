"""Static sensitivity check for labels present only on simulated Pods."""
from copy import deepcopy
import json
from pathlib import Path
import sys

from netpolguard.probe_planner.relation_pilot import plan_relations
from scripts.compare_npguard_ticket import analyzer, check, read, ROOT
from scripts.synthetic_lab import generate


def fixture(split):
    _, files = next(generate(split))
    tam, before = files["tam"], files["before"]["items"]
    beta = next(w for w in tam["workloads"] if w["id"] == "beta")
    extra = {"injected": "yes"}
    policy = dict(apiVersion="networking.k8s.io/v1", kind="NetworkPolicy",
                  metadata=dict(name="extra-access", namespace=beta["namespace"]),
                  spec=dict(podSelector=dict(matchLabels=extra), policyTypes=["Ingress"],
                            ingress=[dict(ports=[dict(protocol="TCP", port=8081)])]))
    projected = deepcopy(before)
    labels = {d["metadata"]["name"]: d["spec"]["template"]["metadata"]["labels"]
              for d in projected if d["kind"] == "Deployment"}
    labels[beta["name"]].update(extra)
    pods = {w["id"]: [dict(namespace=w["namespace"], labels=labels[w["name"]])]
            for w in tam["workloads"]}
    plans = [plan_relations(tam, before, before + [policy], tam, inventory=inv)["selected"]
             for inv in (None, pods)]
    return tam, projected, policy, plans


def run(binary, dest):
    from hashlib import sha256
    sha = sha256(binary.read_bytes()).hexdigest()
    check(sha == read(ROOT.parent / "docs/experiments/npguard-ticket.json")["binarySha256"], "Binary mismatch")
    dest.mkdir()
    result = dict(runtimeExecuted=False, binarySha256=sha, layouts={})
    for layout in ("single", "split"):
        tam, projected, policy, (static, live) = fixture(layout == "split")
        analyze = analyzer(binary, dest, layout, [], {"all": tam})
        check(not analyze(layout + "-base", projected)["all"], "Invalid baseline")
        labels = analyze(layout + "-change", projected + [policy])["all"]
        drift = {k.split("/", 1)[1]: v for k, v in labels.items()}
        check(drift == {x + "-beta-81": "over-permission" for x in ("client", "guest")}, drift)
        check(not static and set(drift) <= set(live), layout)
        result["layouts"][layout] = dict(templatePlan=static, simulatedInventoryPlan=live, drift=drift)
    (dest / "summary.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]))
