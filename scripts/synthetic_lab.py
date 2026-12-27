"""Build isolated synthetic Kubernetes inputs, without accessing a cluster."""
import json
import sys
from copy import deepcopy
from pathlib import Path

from netpolguard.runtime.controls import validate_controls
from netpolguard.tam import validate_tam
from scripts.rq2_synthetic import model, plan_relations, resource, scenarios

IMAGE = "python:3.12.9-alpine3.21@sha256:28b8a72c4e0704dd2048b79830e692e94ac2d43d30c914d54def6abf74448a4e"
SERVER = """import socket, selectors, sys
sel = selectors.DefaultSelector()
for port in sys.argv[1:]:
    sock = socket.socket()
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(('', int(port)))
    sock.listen(64)
    sel.register(sock, selectors.EVENT_READ)
while True:
    for key, _ in sel.select():
        key.fileobj.accept()[0].close()
"""


def complete(dep, ports):
    template = dep["spec"]["template"]
    labels = template["metadata"]["labels"]
    key = "identity" if "identity" in labels else "npg-helper"
    dep["spec"].update(replicas=1, selector={"matchLabels": {key: labels[key]}})
    template["spec"] = dict(automountServiceAccountToken=False,
        securityContext=dict(runAsNonRoot=True, runAsUser=10001, seccompProfile={"type": "RuntimeDefault"}),
        containers=[dict(name="listener", image=IMAGE, command=["python", "-B", "-c", SERVER, *map(str, ports)],
            ports=[dict(containerPort=p) for p in ports],
            readinessProbe=dict(tcpSocket=dict(port=ports[-1]), periodSeconds=2),
            resources=dict(requests=dict(cpu="10m", memory="24Mi"), limits=dict(cpu="200m", memory="64Mi")),
            securityContext=dict(allowPrivilegeEscalation=False, readOnlyRootFilesystem=True,
                                 capabilities=dict(drop=["ALL"])))])


def helper(name, ns):
    return dict(id=name, kind="Deployment", name=name, namespace=ns, matchLabels={"npg-helper": name})


def render(snapshot, witness, sentinel):
    docs = deepcopy(snapshot)
    for doc in docs:
        if doc["kind"] == "Deployment":
            complete(doc, [8080, 8081])
        if doc["kind"] != "NetworkPolicy":
            continue
        spec = doc["spec"]
        if "ingress" in spec:
            for rule in spec["ingress"]:
                for port in rule.get("ports", []):
                    port["port"] += 8000
            spec["ingress"].append({"from": [{"podSelector": {"matchLabels": witness["matchLabels"]}}]})
        if "egress" in spec:
            spec["egress"].append({"to": [{"podSelector": {"matchLabels": sentinel["matchLabels"]}}]})
    for item, ports in [(witness, [8080]), (sentinel, [8090, 8091])]:
        dep = resource("Deployment", item["name"], item["namespace"],
                       spec={"template": {"metadata": {"labels": item["matchLabels"]}}})
        complete(dep, ports)
        docs.append(dep)
    docs.append(resource("NetworkPolicy", "sentinel-access", sentinel["namespace"],
        spec=dict(policyTypes=["Ingress"], podSelector=dict(matchLabels=sentinel["matchLabels"]),
                  ingress=[dict(ports=[dict(protocol="TCP", port=8090)])])))
    return docs


def verify(docs, tam, sentinel, reference):
    extended = deepcopy(tam)
    extended["workloads"].append(sentinel)
    expected = dict(reference)
    for rel in tam["relations"]:
        key = f"listener-{rel['destination']}-{rel['port']}"
        if key in expected:
            continue
        extended["relations"].append(dict(rel, id=key, source="witness", expected="allow"))
        expected[key] = "allow"
    for src in ("client", "guest"):
        for port, value in [(8090, "allow"), (8091, "deny")]:
            key = f"{src}-{port}"
            extended["relations"].append(dict(id=key, source=src, destination="sentinel",
                                               protocol="TCP", port=port, expected=value))
            expected[key] = value
    if validate_tam(extended) or model(docs, extended) != expected:
        raise ValueError("Control or application path changed")
    return extended


def generate(split):
    prefix = "npg-split-" if split else "npg-single-"
    for case, original, old, new in scenarios(split, prefix):
        witness = helper("witness", prefix + ("back" if split else "front"))
        sentinel = helper("sentinel", prefix + "front")
        tam = deepcopy(original)
        tam["workloads"].append(witness)
        for rel in tam["relations"]:
            rel["port"] += 8000
        controls = dict(listenerSource="witness", sentinel=dict(id="sentinel", namespace=sentinel["namespace"],
                        podSelector=sentinel["matchLabels"]), ports={"TCP": dict(allow=8090, deny=8091)})
        validate_controls(controls, {w["id"]: w for w in tam["workloads"]})
        if validate_tam(tam):
            raise ValueError(validate_tam(tam))
        before, after = (render(d, witness, sentinel) for d in (old, new))
        for docs, source in [(before, old), (after, new)]:
            verify(docs, tam, sentinel, model(source, original))
        plan = plan_relations(tam, before, after, tam)
        if plan != plan_relations(original, old, new, original):
            raise ValueError(case)
        opened = [d for d in before if d["kind"] != "NetworkPolicy" or d["metadata"]["name"] == "sentinel-access"]
        open_tam = deepcopy(tam)
        for rel in open_tam["relations"]:
            rel["expected"] = "allow"
        open_tam["metadata"]["revision"] = "open"
        verify(opened, open_tam, sentinel, {r["id"]: "allow" for r in open_tam["relations"]})
        expected = {r["id"]: r["expected"] for r in tam["relations"]}
        if model(old, original) != expected:
            raise ValueError(f"Baseline differs from intent: {case}")
        predicted = model(new, original)
        labels = {rid: ("match" if value == expected[rid] else
                        "over-permission" if value == "allow" else "under-permission")
                  for rid, value in predicted.items()}
        yield case, dict(tam=tam, controls=controls, plan=plan, static_labels=labels,
                         opened=resource_list(opened), open_tam=open_tam,
                         before=resource_list(before), after=resource_list(after))


def resource_list(items):
    return dict(apiVersion="v1", kind="List", items=items)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    root.mkdir()
    for split in (False, True):
        for case, files in generate(split):
            folder = root / ("split" if split else "single") / case
            folder.mkdir(parents=True)
            for name, data in files.items():
                (folder / (name + ".json")).write_text(json.dumps(data, indent=2), encoding="utf8")
