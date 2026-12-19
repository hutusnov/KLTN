"""Advisory comparison of rendered and observed policies in TAM namespaces."""
from .dedicated import canonical


def normalized(spec):
    value = canonical(spec)
    value.setdefault("policyTypes", ["Egress", "Ingress"] if value.get("egress") else ["Ingress"])
    for side in ("ingress", "egress"):
        for rule in value.get(side, []):
            for port in rule.get("ports", []):
                port.setdefault("protocol", "TCP")
        if value.get(side) == []:
            del value[side]
    return canonical(value)


def policy_gap(tam, after, snapshot, default_namespace="default"):
    spaces = {w["namespace"] for w in tam["workloads"]}

    def index(items):
        result = {}
        for item in items:
            if item.get("kind", "NetworkPolicy") != "NetworkPolicy":
                continue
            meta = item["metadata"]
            ns = meta.get("namespace") or default_namespace
            if ns in spaces:
                key = ns + "/" + meta["name"]
                result[key] = normalized(item["spec"])
        return result

    desired = index(after)
    seen = index(snapshot["policies"])
    return dict(onlyInCluster=sorted(seen.keys() - desired.keys()),
                onlyInManifest=sorted(desired.keys() - seen.keys()),
                changed=sorted(k for k in seen.keys() & desired.keys() if seen[k] != desired[k]))
