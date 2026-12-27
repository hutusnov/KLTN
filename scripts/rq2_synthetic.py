"""Application-independent, static-only challenge cases for the frozen S2 pilot."""
import argparse
from copy import deepcopy
import json
from pathlib import Path

from netpolguard.mutations.model import evaluate
from netpolguard.probe_planner import build_plan
from netpolguard.probe_planner.relation_pilot import plan_relations


def resource(kind, name, namespace=None, **fields):
    api = {"Deployment": "apps/v1", "NetworkPolicy": "networking.k8s.io/v1"}.get(kind, "v1")
    metadata = {"name": name}
    if namespace:
        metadata["namespace"] = namespace
    return {"apiVersion": api, "kind": kind, "metadata": metadata, **fields}


def scenarios(split, prefix=""):
    front, back = prefix+"front", prefix+("back" if split else "front")
    ns = [resource("Namespace", x) for x in sorted({front, back})]
    for item in ns:
        item["metadata"]["labels"] = {"zone": item["metadata"]["name"]}
    deps, workloads, relations = [], [], []
    for name in ("client", "guest", "alpha", "beta"):
        space = front if name in ("client", "guest") else back
        labels = {"identity": prefix+name, "tier": "caller" if name in ("client","guest") else "server"}
        workloads.append(dict(id=name, kind="Deployment", name=prefix+name,
                              namespace=space, matchLabels={"identity": prefix+name}))
        deps.append(resource("Deployment", prefix+name, space,
                             spec={"template":{"metadata":{"labels":labels}}}))
    for dst in ("alpha", "beta"):
        for src in ("client", "guest"):
            for port in (80, 81):
                relations.append(dict(id=f"{src}-{dst}-{port}", source=src, destination=dst,
                                      port=port, protocol="TCP",
                                      expected="allow" if src=="client" and port==80 else "deny"))
    relations.append(dict(id="other", source="client", destination="guest",
                          port=80, protocol="TCP", expected="allow"))
    tam = dict(apiVersion="netpolguard/v1alpha1", kind="TargetAccessMatrix",
               metadata=dict(name="synthetic", revision="1"), workloads=workloads, relations=relations)

    def selector(name):
        return {"matchLabels":{"identity":prefix+name}}

    def policy(name, target):
        peer = {"podSelector":selector("client"), "namespaceSelector":{"matchLabels":{"zone":front}}}
        return resource("NetworkPolicy", prefix+name, back,
                        spec={"policyTypes":["Ingress"], "podSelector":selector(target),
                              "ingress":[{"from":[peer], "ports":[{"protocol":"TCP","port":80}]}]})

    a, b = policy("one","alpha"), policy("two","beta")
    base = ns+deps+[a,b]
    for case in ("remove", "overlap", "retarget", "many-targets", "egress", "combined",
                 "peer-namespace", "namespace-label", "pod-label", "unchanged"):
        after = deepcopy(base)
        one, two = after[-2:]
        if case == "remove":
            after.remove(one)
        if case == "overlap":
            after.append(policy("copy","alpha"))
            one["spec"]["ingress"] = []
        if case == "retarget":
            one["spec"]["podSelector"] = selector("beta")
        if case == "many-targets":
            one["spec"]["podSelector"] = {"matchLabels":{"tier":"server"}}
            one["spec"]["ingress"] = [{}]
        if case in ("egress", "combined"):
            after.append(resource("NetworkPolicy",prefix+"out",front,
                                  spec={"policyTypes":["Egress"],"podSelector":selector("client"),"egress":[]}))
        if case == "combined":
            two["spec"]["ingress"] = [{}]
        if case == "peer-namespace":
            one["spec"]["ingress"][0]["from"][0]["namespaceSelector"]["matchLabels"]["zone"] = "absent"
        if case == "namespace-label":
            next(x for x in after if x["metadata"]["name"] == front)["metadata"]["labels"]["zone"] = "changed"
        if case == "pod-label":
            after[len(ns)]["spec"]["template"]["metadata"]["labels"]["tier"] = "other"
        yield case, tam, base, after


def model(snapshot, tam):
    docs = []
    for obj in snapshot:
        if obj["kind"] == "Deployment":
            obj = {"kind":"Pod","metadata":{**obj["metadata"], **obj["spec"]["template"]["metadata"]}}
        docs.append(obj)
    return evaluate(docs, tam)


def compare(split, prefix=""):
    for case, tam, before, after in scenarios(split, prefix):
        expected = {r["id"]:r["expected"] for r in tam["relations"]}
        if model(before, tam) != expected:
            raise ValueError("Baseline mismatch")
        s1 = build_plan(tam, "change-aware", before, after, tam)
        s2 = plan_relations(tam, before, after, tam)
        observed = model(after, tam)
        drift = {k for k in expected if observed[k] != expected[k]}
        namespace = {r["relationId"] for r in s1["selectedRelations"]}
        selected = set(s2["selected"])
        yield dict(case=case, split=split, full=len(expected), namespace=len(namespace),
                   relation=len(selected), fallback=s2["fallbackReason"], selected=sorted(selected),
                   modeledDrift=sorted(drift), omittedS1=sorted(drift-namespace),
                   omittedS2=sorted(drift-selected), runtimeExecuted=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    rows = list(compare(False))+list(compare(True))
    with parser.parse_args().output.open("x", encoding="utf8") as f:
        json.dump(rows,f,indent=2)
    for r in rows:
        print(r["split"],r["case"],r["namespace"],r["relation"],len(r["modeledDrift"]),r["omittedS2"])
