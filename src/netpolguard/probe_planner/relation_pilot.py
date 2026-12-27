"""Experimental logical selector. Require validated manifests and a verified baseline."""
from ..change_analyzer.analysis import _index
from ..documents import DocumentInputError
from ..oam import tam_digest
from ..tam import validate_tam


def _matches(labels, query):
    return all(labels.get(k) == v for k, v in query.items())


def plan_relations(tam, before, after, baseline_tam=None, *, default_namespace="default", inventory=None):
    """Select incident TAM edges for a set of policy-only edits on fixed Deployments."""
    if validate_tam(tam):
        raise DocumentInputError("Invalid TAM")
    all_ids = {r["id"] for r in tam["relations"]}

    def result(selected, reason=None):
        return {"selectionRule": "relation-endpoints-v1", "heuristic": True,
                "runtimeExecuted": False, "ciVerdict": "not-evaluated",
                "fallbackReason": reason, "selected": sorted(selected),
                "untested": sorted(all_ids - selected)}

    if baseline_tam is None or validate_tam(baseline_tam) or tam_digest(tam) != tam_digest(baseline_tam):
        return result(all_ids, "baseline-missing-or-changed")
    old, new = (_index(snapshot, default_namespace) for snapshot in (before, after))
    changed = [k for k in sorted(old.keys() | new.keys()) if old.get(k) != new.get(k)]
    if any(k[:2] != ("networking.k8s.io", "NetworkPolicy") for k in changed):
        return result(all_ids, "non-policy-change")

    workloads = []
    for w in tam["workloads"]:
        dep = old.get(("apps", "Deployment", w["namespace"], w["name"]))
        if w["kind"] != "Deployment" or not dep:
            return result(all_ids, "missing-deployment")
        try:
            labels = dep["spec"]["template"]["metadata"]["labels"]
        except (TypeError, KeyError):
            return result(all_ids, "missing-labels")
        if not isinstance(labels, dict) or not _matches(labels, w.get("matchLabels", {})):
            return result(all_ids, "inconsistent-labels")
        workloads.append((w, labels))
        if inventory is not None:
            pods = inventory.get(w["id"])
            if not pods:
                return result(all_ids, "missing-live-workload")
            for pod in pods:
                if (pod.get("namespace") != w["namespace"] or not isinstance(pod.get("labels"), dict)
                        or not _matches(pod["labels"], w.get("matchLabels", {}))):
                    return result(all_ids, "inconsistent-live-labels")
                workloads.append((w, pod["labels"]))

    endpoints = {"Ingress": set(), "Egress": set()}
    for key in changed:
        for snapshot in (old, new):
            if key not in snapshot:
                continue
            policy = snapshot[key]
            spec = policy.get("spec")
            if policy["apiVersion"] != "networking.k8s.io/v1" or not isinstance(spec, dict):
                return result(all_ids, "unsupported-policy")
            directions = spec.get("policyTypes")
            if (not isinstance(directions, list) or not directions
                    or any(t not in ("Ingress", "Egress") for t in directions)
                    or any(t.lower() in spec and t not in directions for t in endpoints)):
                return result(all_ids, "ambiguous-direction")
            selector = spec.get("podSelector")
            if not isinstance(selector, dict) or set(selector) - {"matchLabels"}:
                return result(all_ids, "unsupported-selector")
            query = selector.get("matchLabels", {})
            if not isinstance(query, dict) or any(not isinstance(v, str) for v in query.values()):
                return result(all_ids, "invalid-labels")
            # Deployment templates alone cannot establish per-revision Pod membership.
            if "pod-template-hash" in query and any(w["namespace"] == key[2] for w, _ in workloads):
                return result(all_ids, "runtime-revision-selector")
            for w, labels in workloads:
                if w["namespace"] == key[2] and _matches(labels, query):
                    for direction in directions:
                        endpoints[direction].add(w["id"])
    selected = {r["id"] for r in tam["relations"]
                if r["destination"] in endpoints["Ingress"] or r["source"] in endpoints["Egress"]}
    return result(selected)
