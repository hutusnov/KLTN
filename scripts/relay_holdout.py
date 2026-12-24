"""Freeze the Relay transfer cases before observation or remediation."""
from copy import deepcopy
from pathlib import Path
import sys

from netpolguard.mutations.corpus import digest
from netpolguard.scope import resolve
from netpolguard.tam import validate_tam
from scripts.synthetic_lab import resource, complete, model, plan_relations
from scripts.prepare_s2 import check, save

NS = "npg-relay"
CLIENTS = ("collector", "indexer", "viewer")
PORTS = (7311, 7312, 7313)
INTENT = ("AAD", "DAA", "ADD")


def grant(names, ports):
    return {"from": [dict(podSelector=dict(matchLabels={"role": n})) for n in names],
            "ports": [dict(port=p, protocol="TCP") for p in ports]}


def ingress(name, dst, rules):
    return resource("NetworkPolicy", name, NS, spec=dict(policyTypes=["Ingress"], ingress=rules,
                    podSelector=dict(matchLabels={"role": dst})))


def generate():
    docs = [resource("Namespace", NS)]
    workloads = []
    for name in (*CLIENTS, "relay", "observer", "canary"):
        dep = resource("Deployment", name, NS, spec=dict(template=dict(metadata=dict(labels=dict(identity=name)))))
        complete(dep, [8090, 8091] if name == "canary" else PORTS)
        labels = {"role": name}
        dep["spec"]["template"]["metadata"]["labels"] = labels
        dep["spec"]["selector"]["matchLabels"] = labels
        docs.append(dep)
        if name != "canary":
            workloads.append(dict(id=name, kind="Deployment", name=name, namespace=NS, matchLabels=labels))
    docs.append(ingress("canary-access", "canary", [grant(CLIENTS, [8090])]))
    opened = deepcopy(docs)
    docs.append(ingress("observer-access", "relay", [grant(["observer"], PORTS)]))
    docs.append(ingress("routes", "relay", [
        grant(["collector", "viewer"], [7311]), grant(["collector"], [7312]),
        grant(["indexer"], [7312, 7313])]))
    rel = [dict(id=f"link-{3*i+j+1:02}", source=src, destination="relay", port=p, protocol="TCP",
                expected="allow" if INTENT[i][j] == "A" else "deny")
           for i, src in enumerate(CLIENTS) for j, p in enumerate(PORTS)]
    tam = dict(apiVersion="netpolguard/v1alpha1", kind="TargetAccessMatrix", metadata=dict(name="relay", revision="1"),
               workloads=workloads, relations=rel)
    controls = dict(listenerSource="observer", sentinel=dict(id="canary", namespace=NS,
                    podSelector=dict(role="canary")), ports={"TCP": dict(allow=8090, deny=8091)})
    expected = {r["id"]: r["expected"] for r in rel}
    check(not validate_tam(tam) and model(docs, tam) == expected, "Baseline")
    check(set(model(opened, tam).values()) == {"allow"}, "Open")
    open_tam = deepcopy(tam)
    for row in open_tam["relations"]:
        row["expected"] = "allow"
    for case, target, kind in [("extra-peer", "link-08", "over-permission"),
                               ("lost-port", "link-06", "under-permission")]:
        after = deepcopy(docs)
        rules = after[-1]["spec"]["ingress"]
        if case == "extra-peer":
            rules[1] = grant(["collector", "viewer"], [7312])
        else:
            rules[2] = grant(["indexer"], [7312])
        actual = model(after, tam)
        check({k for k in expected if actual[k] != expected[k]} == {target}, case)
        check(resolve(tam, controls, docs) == resolve(tam, controls, after), case)
        snapshots = {k: dict(apiVersion="v1", kind="List", items=v)
                     for k, v in (("opened", opened), ("before", docs), ("after", after))}
        yield case, deepcopy(dict(**snapshots, tam=tam, open_tam=open_tam, controls=controls,
                             plan=plan_relations(tam, docs, after, tam),
                             static_labels={k: kind if k == target else "match" for k in expected}))


def freeze():
    return {case: {k: digest(v) for k, v in files.items()} for case, files in generate()}


if __name__ == "__main__":
    save(Path(sys.argv[1]), freeze())
