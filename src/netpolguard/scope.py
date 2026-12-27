"""Resolve declared Deployment selectors against a rendered snapshot, without cluster access."""
from .change_analyzer.analysis import _index
from .runtime.controls import validate_controls
from .runtime.core import require
from .runtime.runner import backend_tam


def resolve(tam, controls, snapshot, default_namespace="default"):
    legacy, _ = backend_tam(tam)
    workloads = {w["id"]: w for w in tam["workloads"]}
    require(isinstance(controls, dict) and isinstance(controls.get("listenerSource"), str),
            "Expected a listener source ID")
    validate_controls(controls, workloads)
    sentinel = controls["sentinel"]
    require(sentinel["id"] not in workloads, "Sentinel ID overlaps a workload")
    require(all(r["protocol"] in controls["ports"] for r in tam["relations"]), "Missing control protocol")
    require(all(w["kind"] == "Deployment" for w in workloads.values()), "Only Deployment TAMs supported")
    namespaces = {w["namespace"] for w in workloads.values()} | {sentinel["namespace"]}
    templates = {}
    for (_, kind, ns, name), obj in _index(snapshot, default_namespace).items():
        if ns not in namespaces:
            continue
        require(kind not in {"Pod", "StatefulSet", "DaemonSet", "Job", "CronJob", "ReplicaSet", "ReplicationController"},
                f"Unsupported workload in scope: {kind}/{ns}/{name}")
        if kind != "Deployment":
            continue
        spec = obj.get("spec")
        require(obj["apiVersion"] == "apps/v1" and isinstance(spec, dict), f"Invalid Deployment {ns}/{name}")
        template = spec.get("template")
        meta = template.get("metadata") if isinstance(template, dict) else None
        labels = meta.get("labels") if isinstance(meta, dict) else None
        require(isinstance(labels, dict) and all(isinstance(v, str) for v in labels.values()),
                f"Invalid template labels for {ns}/{name}")
        count = spec.get("replicas", 1)
        require(type(count) is int and count >= 0, f"Invalid replicas for {ns}/{name}")
        templates[ns, name] = labels, count, template.get('spec', {})
    selected = {}
    used = set()
    for entry in [*legacy["workloads"], sentinel]:
        key = entry["id"]
        query = entry["podSelector"]
        require(bool(query), f"Empty selector: {key}")
        matches = sorted(k for k, (labels, _, _) in templates.items()
                         if k[0] == entry["namespace"] and query.items() <= labels.items())
        require(len(matches) == 1, f"{key}: expected one Deployment, found {len(matches)}")
        target = matches[0]
        if key in workloads:
            require(target[1] == workloads[key]["name"], f"{key}: selector resolves to {target[1]}")
        require(target not in used, f"Overlapping Deployment: {key}")
        used.add(target)
        _, count, pod_spec = templates[target]
        require(isinstance(pod_spec, dict) and pod_spec.get("hostNetwork", False) is False,
                f"Unsupported hostNetwork or invalid Pod spec: {key}")
        require(count > 0, f"No replicas: {key}")
        selected[key] = dict(namespace=target[0], deployment=target[1], replicas=count)
    attempts = {r["id"]: selected[r["source"]]["replicas"] * selected[r["destination"]]["replicas"]
                for r in tam["relations"]}
    return dict(resolved=selected, relationPairs=attempts, fullPairs=sum(attempts.values()),
                runtimeExecuted=False, ciVerdict="not-evaluated")
