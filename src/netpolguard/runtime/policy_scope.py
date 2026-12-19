"""Advisory comparison of rendered and observed policies in TAM namespaces."""
from .dedicated import canonical


def normalized(spec):
    if not isinstance(spec, dict):
        return None
    value = canonical(spec)
    value.setdefault("policyTypes", ["Egress", "Ingress"] if value.get("egress") else ["Ingress"])
    for side in ("ingress", "egress"):
        if not isinstance(value.get(side, []), list):
            return None
        for rule in value.get(side, []):
            if not isinstance(rule, dict) or not isinstance(rule.get("ports", []), list):
                return None
            for port in rule.get("ports", []):
                if not isinstance(port, dict):
                    return None
                port.setdefault("protocol", "TCP")
        if value.get(side) == []:
            del value[side]
    return canonical(value)


def policy_gap(tam, after, snapshot, default_namespace="default"):
    spaces = {w["namespace"] for w in tam["workloads"]}

    unchecked = set()

    def index(items):
        result = {}
        for item in items:
            if item.get("kind", "NetworkPolicy") != "NetworkPolicy":
                continue
            meta = item["metadata"]
            ns = meta.get("namespace") or default_namespace
            if ns in spaces:
                key = ns + "/" + meta["name"]
                spec = normalized(item.get("spec"))
                if spec is None or key in result:
                    unchecked.add(key)
                result[key] = spec
        return result

    desired = index(after)
    seen = index(snapshot["policies"])
    for key in unchecked:
        desired.pop(key, None)
        seen.pop(key, None)
    result = dict(onlyInCluster=sorted(seen.keys() - desired.keys()),
                  onlyInManifest=sorted(desired.keys() - seen.keys()),
                  changed=sorted(k for k in seen.keys() & desired.keys() if seen[k] != desired[k]))
    if unchecked:
        result["uncompared"] = sorted(unchecked)
    return result
