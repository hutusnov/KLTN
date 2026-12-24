"""Exploratory retrieval by Kubernetes field, independent of workload names and expected labels."""
API = "https://kubernetes.io/docs/reference/kubernetes-api/networking/network-policy-v1/"
NOTES = {
    "NetworkPolicyIngressRule.ports": "A list of ports matches any listed port. The same source list applies to all those ports. An omitted or empty ports field matches every port.",
    "NetworkPolicyIngressRule.from": "Any listed source is sufficient for the source condition. An omitted or empty from field matches every source. Each listed peer grants access, never a denial.",
    "NetworkPolicySpec.ingress": "Each ingress rule is an alternative grant. A connection must satisfy both the source and port conditions in one rule. Other matching policies can also grant access.",
    "NetworkPolicyPort.protocol": "The protocol must match along with the port. TCP is the default when protocol is omitted.",
    "NetworkPolicyPeer.podSelector": "A peer selected by podSelector alone is restricted to the namespace containing the policy.",
}


def retrieve(policy):
    weights = dict.fromkeys(NOTES, 0)
    rules = policy["spec"]["ingress"]
    weights["NetworkPolicySpec.ingress"] = 2
    for rule in rules:
        for field in ("ports", "from"):
            key = "NetworkPolicyIngressRule." + field
            weights[key] = max(weights[key], 1 if len(rule.get(field, [])) == 1 else 3)
        if any("protocol" in p for p in rule.get("ports", [])):
            weights["NetworkPolicyPort.protocol"] = 1
        if any("podSelector" in p for p in rule.get("from", [])):
            weights["NetworkPolicyPeer.podSelector"] = 1
    keys = sorted(weights, key=lambda k: (-weights[k], k))[:2]
    return {k: NOTES[k] for k in keys}
