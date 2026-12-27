"""Static checks for the pinned, Service-backed TCP benchmark profiles only."""
import re
from collections import Counter, defaultdict

from scripts.score_single_node import check


def resolve(value, containers):
    if isinstance(value, str):
        ports = [p["containerPort"] for c in containers for p in c.get("ports", [])
                 if p.get("name") == value and p.get("protocol", "TCP") == "TCP"]
        check(len(ports) == 1, f"Ambiguous or missing named port {value}")
        value = ports[0]
    check(type(value) is int and 1 <= value <= 65535, "Invalid TCP port")
    return value


def audit(manifest, tam):
    items = manifest["items"]
    deps = [x for x in items if x["kind"] == "Deployment"]
    templates = {(x["metadata"]["namespace"], x["metadata"]["name"]): x["spec"]["template"] for x in deps}
    check(len(templates) == len(deps), "Duplicate Deployment")
    images = set()
    for template in templates.values():
        spec = template["spec"]
        for c in spec["containers"] + spec.get("initContainers", []):
            check(re.fullmatch(r".+@sha256:[0-9a-f]{64}", c["image"]), "Unpinned image")
            images.add(c["image"])
    workloads = {}
    for w in tam["workloads"]:
        key = (w["namespace"], w["name"])
        matches = [k for k, t in templates.items() if k[0] == key[0]
                   and w["matchLabels"].items() <= t["metadata"]["labels"].items()]
        check(matches == [key], f"Workload selector mismatch {key}")
        workloads[w["id"]] = key
    endpoints = defaultdict(list)
    for s in items:
        if s["kind"] != "Service":
            continue
        spec = s["spec"]
        selector = spec.get("selector")
        check(selector, "Missing Service selector")
        matches = [k for k, t in templates.items() if k[0] == s["metadata"]["namespace"]
                   and selector.items() <= t["metadata"]["labels"].items()]
        check(len(matches) == 1, "Service must target one deployment in this benchmark")
        key = matches[0]
        containers = templates[key]["spec"]["containers"]
        for p in spec["ports"]:
            check(p.get("protocol", "TCP") == "TCP", "Unexpected non-TCP service")
            target = resolve(p.get("targetPort", p["port"]), containers)
            endpoints[key, target].append([s["metadata"]["name"], p["port"]])
    covered = Counter()
    probes = Counter()
    for r in tam["relations"]:
        pair = (workloads[r["destination"]], r["port"])
        check(r["protocol"] == "TCP" and pair in endpoints, f"Unknown Pod port for {r['id']}")
        if r["expected"] == "deny" and r["source"] == "npg-outsider":
            covered[pair] += 1
    check(covered == Counter({k: 1 for k in endpoints}), "Missing or duplicate negative control")
    mappings = []
    for (key, port), services in sorted(endpoints.items()):
        kinds = [kind for c in templates[key]["spec"]["containers"]
                 for kind, spec in c.get("readinessProbe", {}).items()
                 if kind in ("httpGet", "grpc", "tcpSocket") and resolve(spec["port"], [c]) == port]
        check(len(kinds) == 1, f"Missing or ambiguous readiness check for {key}")
        probes[kinds[0]] += 1
        for name, exposed in services:
            if exposed != port:
                mappings.append(dict(service=name, servicePort=exposed, podPort=port))
    return dict(deployments=len(deps), distinctImageReferences=len(images), relations=len(tam["relations"]),
                destinations=len(endpoints), readiness=dict(probes), remapped=mappings)

if __name__ == "__main__":
    import json
    from scripts.pre_policy_scale import prepare_open
    for profile in ("small", "medium", "train-ticket"):
        for name, data in prepare_open(profile)["inputs"].items():
            print(profile, name, json.dumps(data["ports"], sort_keys=True))
