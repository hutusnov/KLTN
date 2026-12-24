"""Freeze two synthetic multi-port inputs before remediation. No cluster or model calls."""
from copy import deepcopy
from pathlib import Path
import sys

from netpolguard.mutations.corpus import digest
from netpolguard.remediation.core import policy
from netpolguard.scope import resolve
from netpolguard.tam import validate_tam
from scripts.synthetic_lab import complete, resource, model, plan_relations
from scripts.prepare_s2 import save, check

NS = "npg-ledger"
CLIENTS = ("reader", "publisher", "archiver")
PORTS = (8111, 8112)
INTENT = {
    "journal": ({"reader", "publisher"}, {"publisher"}),
    "vault": ({"reader", "archiver"}, {"archiver", "publisher"}),
}


def peer(name):
    return dict(podSelector=dict(matchLabels=dict(identity=name)))


def rule(names, ports):
    return {"from": [peer(n) for n in sorted(names)],
            "ports": [dict(protocol="TCP", port=p) for p in ports]}


def ingress(name, target, rules):
    return resource("NetworkPolicy", name, NS, spec=dict(
        policyTypes=["Ingress"], ingress=rules, **peer(target)))


def generate():
    docs = [resource("Namespace", NS)]
    workloads = []
    for name in (*CLIENTS, *INTENT, "witness", "sentinel"):
        labels = dict(identity=name)
        dep = resource("Deployment", name, NS, spec=dict(template=dict(metadata=dict(labels=labels))))
        complete(dep, [8090, 8091] if name == "sentinel" else list(PORTS))
        docs.append(dep)
        if name != "sentinel":
            workloads.append(dict(id=name, name=name, kind="Deployment", namespace=NS, matchLabels=labels))
    docs.append(ingress("sentinel-access", "sentinel", [rule(CLIENTS, [8090])]))
    opened = deepcopy(docs)
    relations = []
    for dst, grants in INTENT.items():
        for port, allowed in zip(PORTS, grants):
            for src in CLIENTS:
                relations.append(dict(id=f"{src}-{dst}-{port}", source=src, destination=dst,
                                      protocol="TCP", port=port, expected="allow" if src in allowed else "deny"))
        docs.append(ingress("listener-"+dst, dst, [rule(["witness"], PORTS)]))
    # Independently specify baseline rules, then test them against the intent table.
    docs.append(ingress("journal-access", "journal",
                        [rule(["reader"], [8111]), rule(["publisher"], PORTS)]))
    docs.append(ingress("vault-access", "vault",
                        [rule(["reader", "archiver"], [8111]), rule(["archiver", "publisher"], [8112])]))
    tam = dict(apiVersion="netpolguard/v1alpha1", kind="TargetAccessMatrix",
               metadata=dict(name="ledger", revision="1"), workloads=workloads, relations=relations)
    controls = dict(listenerSource="witness", sentinel=dict(id="sentinel", namespace=NS,
                    podSelector=dict(identity="sentinel")), ports={"TCP": dict(allow=8090, deny=8091)})
    expected = {r["id"]: r["expected"] for r in relations}
    check(not validate_tam(tam) and model(docs, tam) == expected, "Baseline differs")
    check(set(model(opened, tam).values()) == {"allow"}, "Open fixture")
    for case, idx, rid, label in [
        ("port-union", -2, "reader-journal-8112", "over-permission"),
        ("peer-intersection", -1, "publisher-vault-8112", "under-permission"),
    ]:
        after = deepcopy(docs)
        rules = after[idx]["spec"]["ingress"]
        if case == "port-union":
            rules[:] = [rule(["publisher", "reader"], PORTS)]
        else:
            rules[1]["from"] = [peer("archiver")]
        policy(after[idx])
        predicted = model(after, tam)
        check({k for k in expected if expected[k] != predicted[k]} == {rid}, case)
        check(resolve(tam, controls, docs) == resolve(tam, controls, after), case)
        open_tam = deepcopy(tam)
        for r in open_tam["relations"]:
            r["expected"] = "allow"
        snapshots = {k: dict(apiVersion="v1", kind="List", items=v)
                     for k, v in (("opened", opened), ("before", docs), ("after", after))}
        yield case, deepcopy(dict(**snapshots, tam=tam, open_tam=open_tam, controls=controls,
                         plan=plan_relations(tam, docs, after, tam),
                         static_labels={k: label if k == rid else "match" for k in expected}))


def freeze(out=None):
    summary = {}
    for case, data in generate():
        summary[case] = {name: digest(value) for name, value in data.items()}
        if out:
            directory = out / case
            directory.mkdir(parents=True)
            for name, value in data.items():
                save(directory / (name + ".json"), value)
    return dict(methodRevision="a9d493fc4c7c902c2dd5c19befd3704c122fcc3d",
                runtimeExecuted=False, candidates=summary)


if __name__ == "__main__":
    destination = Path(sys.argv[1])
    destination.mkdir()
    save(destination / "manifest.json", freeze(destination))
