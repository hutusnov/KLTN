"""Dedicated source Pods and a fail-closed Cilium 1.18 policy barrier."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import tempfile
import time
import uuid

from .core import ValidationError, plan, require
from .probe import probe
from .progress import checkpoint
from .safety import assess, validate_scope

IMAGE = "python:3.12.9-alpine3.21@sha256:28b8a72c4e0704dd2048b79830e692e94ac2d43d30c914d54def6abf74448a4e"
MARKER = "netpolguard.io/probe-run"


def canonical(value):
    # Policy rule/peer/port ordering has no semantic significance here.
    if isinstance(value, dict):
        return {k: canonical(v) for k, v in sorted(value.items())}
    if isinstance(value, list):
        return sorted((canonical(v) for v in value), key=lambda x: json.dumps(x, sort_keys=True))
    return value


def selector(value, namespace):
    require(set(value) <= {"matchLabels"}, "Barrier supports matchLabels only")
    labels = {"k8s:" + k: v for k, v in value.get("matchLabels", {}).items()}
    labels["k8s:io.kubernetes.pod.namespace"] = namespace
    return {"matchLabels": labels}


def peer_selector(peer, namespace):
    """Translate explicit namespace labels as Cilium v1.18.3 does for KNP peers."""
    if set(peer) == {"podSelector"}:
        return selector(peer["podSelector"], namespace)
    require(set(peer) in ({"namespaceSelector"}, {"namespaceSelector", "podSelector"}),
            "Barrier supports Pod and namespace selectors only; no IP blocks")
    ns = peer["namespaceSelector"]
    pod = peer.get("podSelector", {})
    require(isinstance(ns, dict) and set(ns) == {"matchLabels"} and
            isinstance(ns["matchLabels"], dict) and ns["matchLabels"] and
            isinstance(pod, dict) and set(pod) <= {"matchLabels"} and
            isinstance(pod.get("matchLabels", {}), dict),
            "Barrier requires explicit namespace matchLabels")
    labels = {"k8s:io.cilium.k8s.namespace.labels." + k: v for k, v in ns["matchLabels"].items()}
    for k, v in pod.get("matchLabels", {}).items():
        require(k != "io.kubernetes.pod.namespace" and not k.startswith("io.cilium.k8s.namespace.labels."),
                "Ambiguous namespace label in Pod selector")
        labels["k8s:" + k] = v
    return {"matchLabels": labels}


def translate(policy):
    """Strict supported KNP subset; never assume an unsupported rule converged."""
    spec, meta = policy["spec"], policy["metadata"]
    require(set(spec) <= {"podSelector", "policyTypes", "ingress", "egress"}, "Unsupported NetworkPolicy field")
    namespace = meta["namespace"]
    result = {"endpointSelector": selector(spec["podSelector"], namespace)}
    types = spec.get("policyTypes", ["Ingress"] + (["Egress"] if spec.get("egress") else []))
    for direction, peers, endpoints in (("ingress", "from", "fromEndpoints"), ("egress", "to", "toEndpoints")):
        rules = []
        for rule in spec.get(direction, []):
            require(set(rule) <= {peers, "ports"}, "Unsupported policy rule")
            ports = []
            for port in rule.get("ports", []):
                require(set(port) <= {"port", "protocol"} and type(port.get("port")) is int,
                        "Dedicated probes require numeric policy ports without ranges")
                ports.append({"ports": [{"port": str(port["port"]), "protocol": port.get("protocol", "TCP")}]})
            for peer in rule.get(peers) or [None]:
                if peer is None:
                    selected = {}
                else:
                    selected = peer_selector(peer, namespace)
                entry = {endpoints: [selected]}
                if ports:
                    entry["toPorts"] = ports
                rules.append(entry)
        if not rules and direction.capitalize() in types:
            rules = [{}]
        if rules:
            result[direction] = rules
    result["enableDefaultDeny"] = {d: d in result for d in ("ingress", "egress")}
    return canonical(result)


def snapshot(client):
    for kind in getattr(client, 'custom_policy_types', ("ciliumnetworkpolicies", "ciliumclusterwidenetworkpolicies")):
        require(not client.run(["get", kind, "-A", "-o", "json"])["items"], "Dedicated mode does not support Cilium custom policies")
    policies = client.run(["get", "networkpolicy", "-A", "-o", "json"])["items"]
    namespaces = client.run(["get", "namespaces", "-o", "json"])["items"]
    return {"policies": sorted(({"metadata": {k: p["metadata"][k] for k in
                            ("name", "namespace", "uid", "resourceVersion")}, "spec": p["spec"]} for p in policies),
                            key=lambda p: p["metadata"]["uid"]),
            "namespaceLabels": {n["metadata"]["name"]: n["metadata"].get("labels", {}) for n in namespaces}}


def wait_for(check, seconds, interval, log, stage):
    start = time.monotonic()
    while True:
        try:
            value = check()
            log.append({"stage": stage, "ready": True, "elapsedSeconds": round(time.monotonic()-start, 3)})
            return value
        except ValidationError as exc:
            elapsed = time.monotonic()-start
            log.append({"stage": stage, "ready": False, "elapsedSeconds": round(elapsed, 3), "reason": str(exc)})
            if elapsed >= seconds:
                raise ValidationError(f"{stage} timed out: {exc}") from exc
            time.sleep(min(interval, seconds-elapsed))


def workload_inventory(client, tam):
    inventory = {w["id"]: client.pods(w) for w in tam["workloads"]}
    uids = [p["uid"] for group in inventory.values() for p in group]
    require(len(uids) == len(set(uids)), "Workload selectors overlap")
    deployments = client.run(["get", "deployments", "-A", "-o", "json"])["items"]
    for workload in tam["workloads"]:
        for deployment in deployments:
            if deployment["metadata"]["namespace"] != workload["namespace"]:
                continue
            labels = deployment["spec"]["template"]["metadata"].get("labels", {})
            if not all(labels.get(k) == v for k, v in workload["podSelector"].items()):
                continue
            desired = deployment["spec"].get("replicas", 1)
            status = deployment.get("status", {})
            require(status.get("observedGeneration", 0) >= deployment["metadata"].get("generation", 1)
                    and all(status.get(k, 0) == desired for k in ("replicas", "updatedReplicas", "readyReplicas", "availableReplicas")),
                    "Deployment rollout not complete: " + deployment["metadata"]["name"])
    return inventory


def imported_matches(repository, policies):
    rules = json.loads(repository["policy"])
    expected = {p["metadata"]["uid"]: translate(p) for p in policies}
    actual = {}
    for rule in rules:
        labels = {v["key"]: v.get("value", "") for v in rule.get("labels", [])}
        require(labels.get("io.cilium.k8s.policy.derived-from") == "NetworkPolicy", "Unexpected imported non-KNP policy")
        uid = labels.get("io.cilium.k8s.policy.uid")
        require(uid not in actual, "Duplicate imported policy UID")
        actual[uid] = canonical({k: v for k, v in rule.items() if k != "labels"})
    require(actual == expected, "Cilium imported policy contents differ from Kubernetes snapshot")


def namespace_keys(policies):
    return sorted({key for policy in policies
                   for direction, field in (("ingress", "from"), ("egress", "to"))
                   for rule in policy["spec"].get(direction, [])
                   for peer in rule.get(field, [])
                   for key in peer.get("namespaceSelector", {}).get("matchLabels", {})})


def check_namespace_identity(status, namespace, frozen, keys):
    identity = status.get("identity") or {}
    labels = identity.get("labels")
    expected = frozen.get("namespaceLabels", {}).get(namespace)
    require(isinstance(expected, dict) and isinstance(labels, list) and
            all(isinstance(item, str) for item in labels) and
            type(identity.get("id")) is int and identity["id"] > 0,
            "Missing namespace or Cilium identity evidence")
    require([item for item in labels if item.startswith("k8s:io.kubernetes.pod.namespace=")]
            == ["k8s:io.kubernetes.pod.namespace=" + namespace], "Cilium endpoint namespace mismatch")
    for key in keys:
        prefix = "k8s:io.cilium.k8s.namespace.labels." + key
        observed = [item.partition("=")[2] for item in labels if item.partition("=")[0] == prefix]
        require(observed == ([expected[key]] if key in expected else []),
                "Cilium namespace label not synchronized: " + namespace + "/" + key)
    return {key: expected.get(key) for key in keys}


def barrier(client, frozen, pods):
    require(snapshot(client) == frozen, "Policies or namespace labels changed while waiting")
    agents = client.run(["get", "pods", "-n", "kube-system", "-l", "k8s-app=cilium", "-o", "json"])["items"]
    keys = namespace_keys(frozen["policies"])
    records = []
    for node in sorted({p["node"] for p in pods}):
        candidates = [a for a in agents if a["spec"].get("nodeName") == node and not a["metadata"].get("deletionTimestamp")]
        require(len(candidates) == 1, "Expected one Cilium agent on each probe/target node")
        agent = candidates[0]
        prefix = ["exec", "-n", "kube-system", agent["metadata"]["name"], "-c", "cilium-agent", "--", "cilium-dbg"]
        repo = client.run(prefix + ["policy", "get", "-o", "json"])
        imported_matches(repo, frozen["policies"])
        endpoints = client.run(prefix + ["endpoint", "list", "-o", "json"])
        checked = []
        for pod in [p for p in pods if p["node"] == node]:
            matches = [e for e in endpoints if e.get("status", {}).get("external-identifiers", {}).get("pod-name") == pod["namespace"] + "/" + pod["name"]]
            require(len(matches) == 1, "Cilium endpoint missing: " + pod["name"])
            endpoint = matches[0]
            status = endpoint["status"]
            revision = status.get("policy", {}).get("realized", {}).get("policy-revision", -1)
            ips = {v for address in status.get("networking", {}).get("addressing", []) for k, v in address.items() if k in ("ipv4", "ipv6")}
            require(pod["ip"] in ips and status.get("state") == "ready", "Endpoint IP/state not ready")
            require(revision >= repo["revision"], "Endpoint has not realized imported policy revision")
            require(status.get("realized", {}).get("options", {}).get("PolicyAuditMode") == "Disabled", "Cilium policy audit mode must be disabled")
            checked.append({"podUID": pod["uid"], "endpointId": endpoint["id"], "revision": revision,
                            "identity": status.get("identity", {}).get("id")})
            if keys:
                checked[-1]["namespaceLabels"] = check_namespace_identity(status, pod["namespace"], frozen, keys)
        latest = client.run(prefix + ["policy", "get", "-o", "json"])
        require(latest["revision"] == repo["revision"] and canonical(json.loads(latest["policy"])) == canonical(json.loads(repo["policy"])),
                "Cilium repository changed during barrier")
        records.append({"node": node, "agentUID": agent["metadata"]["uid"], "repositoryRevision": repo["revision"], "endpoints": checked})
    return records


def pod_manifest(source, raw, run_id, name, *, cpu_limit="100m"):
    require(cpu_limit in ("100m", "500m", "1000m"), "Unsupported probe CPU limit")
    return {"apiVersion": "v1", "kind": "Pod", "metadata": {
        "name": name, "namespace": source["namespace"], "labels": deepcopy(source["labels"]),
        "annotations": {MARKER: run_id},
        # Prevent a ReplicaSet with matching labels from adopting this Pod.
        "ownerReferences": [{"apiVersion": "v1", "kind": "Pod", "name": source["name"],
                             "uid": source["uid"], "controller": True, "blockOwnerDeletion": False}]},
        "spec": {"nodeName": source["node"], "serviceAccountName": raw["spec"].get("serviceAccountName", "default"),
                 "automountServiceAccountToken": False, "restartPolicy": "Never", "activeDeadlineSeconds": 3600,
                 "terminationGracePeriodSeconds": 1,
                 # Container is usable but the Pod never joins ready Service endpoints.
                 "readinessGates": [{"conditionType": "netpolguard.io/not-a-service-backend"}],
                 "securityContext": {"runAsNonRoot": True, "runAsUser": 65532, "seccompProfile": {"type": "RuntimeDefault"}},
                 "containers": [{"name": "probe", "image": IMAGE, "command": ["python3", "-c", "import time; time.sleep(3600)"],
                     "securityContext": {"allowPrivilegeEscalation": False, "readOnlyRootFilesystem": True, "capabilities": {"drop": ["ALL"]}},
                     "resources": {"requests": {"cpu": "5m", "memory": "16Mi"}, "limits": {"cpu": cpu_limit, "memory": "64Mi"}}}]}}


def probe_record(raw):
    status, meta, spec = raw.get("status", {}), raw["metadata"], raw["spec"]
    require(status.get("phase") == "Running" and status.get("podIP") and not meta.get("deletionTimestamp"), "Probe Pod not running")
    containers = status.get("containerStatuses", [])
    require(len(containers) == 1 and containers[0].get("ready"), "Probe container not ready")
    require(not any(c["type"] == "Ready" and c["status"] == "True" for c in status.get("conditions", [])), "Probe unexpectedly became a Service backend")
    return {"name": meta["name"], "namespace": meta["namespace"], "uid": meta["uid"], "ip": status["podIP"],
            "node": spec["nodeName"], "labels": meta["labels"], "containers": ["probe"],
            "restarts": {"probe": containers[0].get("restartCount", 0)}}


def dedicated_probe(tam, client, context, *, timeout=2, attempts=3, wait_timeout=180, interval=2,
                    trial_interval=1, selected=None, analysis=None, evidence=None,
                    allowed_namespaces=None, max_probe_pods=100, max_measurement_attempts=10000,
                    max_total_attempts=60000, probe_cpu_limit="100m", scope_check=None):
    evidence = evidence if evidence is not None else {}
    run_started = time.monotonic()
    evidence.update(mode="dedicated", runId=uuid.uuid4().hex, waits=[], cleanup=[], sourceMapping=[], status="preparing")
    evidence["runStartedAt"] = datetime.now(timezone.utc).isoformat()
    require(0 < wait_timeout <= 1800 and 0 < interval <= 30, "Invalid readiness wait settings")
    require(0 < timeout <= 30 and type(attempts) is int and 1 <= attempts <= 5 and 0 <= trial_interval <= 30, "Invalid trial settings")
    require(probe_cpu_limit in ("100m", "500m", "1000m"), "Unsupported probe CPU limit")
    evidence["probeResources"] = {"cpuLimit": probe_cpu_limit, "cpuRequest": "5m", "memoryLimit": "64Mi", "memoryRequest": "16Mi"}
    expected = plan(tam)
    if selected is not None:
        require(all(f in expected and expected[f] == v for f, v in selected.items()), "Invalid selected flows")
        expected = selected
    stages = evidence.setdefault("stageSeconds", {})
    phase = "workloadReadiness"
    since = run_started

    def advance(next_phase):
        nonlocal phase, since
        now = time.monotonic()
        stages[phase] = now - since
        phase, since = next_phase, now
        checkpoint(next_phase or "finished")

    created = []
    try:
        checkpoint("workloads")
        validate_scope(tam, allowed_namespaces, getattr(client, 'control_config', None))
        inventory = wait_for(lambda: workload_inventory(client, tam), wait_timeout, interval, evidence["waits"], "workload-readiness")
        evidence["originalInventory"] = inventory
        if scope_check is not None:
            scope_check(inventory)
        advance("preflight")
        control_sources = [w['id'] for w in tam['workloads']
                           if hasattr(client, 'requires_control_source') and client.requires_control_source(w['id'])]
        evidence['safetyBudget'] = assess(tam, inventory, expected, attempts, control_sources,
            allowed_namespaces=allowed_namespaces, max_probe_pods=max_probe_pods,
            max_attempts=max_measurement_attempts, max_total_attempts=max_total_attempts,
            controls_enabled=bool(getattr(client, 'control_config', None)))
        require(evidence['safetyBudget']['accepted'], 'Resolved measurement plan exceeds safety budget')
        frozen = snapshot(client)
        for policy in frozen["policies"]:
            translate(policy)  # Reject unsupported constructs before creating Pods.
        evidence["policySnapshot"] = frozen
        evidence["policySnapshotSha256"] = hashlib.sha256(json.dumps(canonical(frozen), sort_keys=True).encode()).hexdigest()
        services = client.run(["get", "services", "-A", "-o", "json"])["items"]
        sources = {w["id"]: [] for w in tam["workloads"]}
        advance("createProbePods")
        with tempfile.TemporaryDirectory() as directory:
            for workload in tam["workloads"]:
                if not any(f.source == workload["id"] for f in expected) and not (
                        hasattr(client, 'requires_control_source') and client.requires_control_source(workload['id'])):
                    continue
                for source in inventory[workload["id"]]:
                    for service in services:
                        sel = service["spec"].get("selector")
                        require(not (service["metadata"]["namespace"] == source["namespace"] and sel and
                                all(source["labels"].get(k) == v for k, v in sel.items()) and service["spec"].get("publishNotReadyAddresses")),
                                "Matching Service publishes unready addresses; cannot safely create probe")
                    raw = client.run(["get", "pod", source["name"], "-n", source["namespace"], "-o", "json"])
                    require(raw["metadata"]["uid"] == source["uid"], "Source Pod replaced before creation")
                    require(len(raw['spec'].get('containers', [])) == 1
                            and not raw['spec'].get('initContainers') and not raw['spec'].get('ephemeralContainers'),
                            'Dedicated source with sidecars/init/ephemeral containers is unsupported')
                    name = "npg-" + evidence["runId"][:12] + "-" + str(len(created))
                    manifest = pod_manifest(source, raw, evidence["runId"], name, cpu_limit=probe_cpu_limit)
                    path = Path(directory) / (name + ".json")
                    path.write_text(json.dumps(manifest), encoding="utf-8")
                    checkpoint()
                    created.append((source["namespace"], name))
                    client.run(["create", "-f", str(path), "-o", "json"])
                    sources[workload["id"]].append((source["namespace"], name))
                    evidence["sourceMapping"].append({"originalUID": source["uid"], "namespace": source["namespace"], "probeName": name})
            advance("probeReadinessAndPolicy")
            def collect():
                return {key: [probe_record(client.run(["get", "pod", name, "-n", ns, "-o", "json"])) for ns, name in values]
                        for key, values in sources.items()}
            ready_sources = wait_for(collect, wait_timeout, interval, evidence["waits"], "probe-container-readiness")
            evidence["sourceInventory"] = ready_sources
            if hasattr(client, 'verify_probe_safety'):
                evidence['identitySafetyBefore'] = client.verify_probe_safety(inventory, ready_sources, evidence['runId'])
            pods = [p for group in list(inventory.values()) + list(ready_sources.values()) for p in group]
            if hasattr(client, 'prepare_controls'):
                control_pods = client.prepare_controls(ready_sources)
                require(not {p['uid'] for p in control_pods} & {p['uid'] for p in pods}, 'Sentinel overlaps measured workloads')
                evidence['controlInventory'] = deepcopy(control_pods)
                evidence['controlConfig'] = deepcopy(client.control_config)
                pods += control_pods
            check = lambda: barrier(client, frozen, pods)
            stage = 'cilium-policy-realization'
            if hasattr(client, 'vpc_barrier'):
                evidence['cni'] = 'aws-vpc'
                stage = 'aws-vpc-policy-endpoints'
                check = lambda: client.vpc_barrier(frozen, pods)
            evidence["barrierBefore"] = wait_for(check, wait_timeout, interval, evidence["waits"], stage)
            identities = {e["podUID"]: e["identity"] for node in evidence["barrierBefore"] for e in node["endpoints"]}
            for mapping in evidence["sourceMapping"]:
                copied = next(p for group in ready_sources.values() for p in group
                              if p["name"] == mapping["probeName"] and p["namespace"] == mapping["namespace"])
                require(identities[copied["uid"]] is not None and identities[copied["uid"]] == identities[mapping["originalUID"]],
                        "Probe network identity differs from original source")
            require(workload_inventory(client, tam) == inventory, "Workloads changed before measurement")
            advance("probeWindow")
            oam, measured = probe(tam, client, context, timeout, attempts, "probe", True, selected=expected,
                                  analysis=analysis, sources=ready_sources, trial_interval=trial_interval)
            advance("stabilityChecks")
            evidence.update(measured)
            evidence["trialIntervalSeconds"] = trial_interval
            try:
                require(workload_inventory(client, tam) == inventory, "Workloads changed during measurement")
                require(collect() == ready_sources, "Probe Pod changed during measurement")
                if hasattr(client, 'verify_controls'):
                    client.verify_controls()
                if hasattr(client, 'verify_probe_safety'):
                    evidence['identitySafetyAfter'] = client.verify_probe_safety(inventory, ready_sources, evidence['runId'])
                after = check()
                evidence["barrierAfter"] = after
                require(after == evidence["barrierBefore"], "Policy state, agent or endpoint identity changed during measurement")
            except ValidationError as exc:
                for row in oam["observations"]:
                    row.update(status="error", detail=str(exc))
                evidence["stabilityError"] = str(exc)
            evidence["status"] = "complete"
            return oam, evidence
    except BaseException as exc:
        evidence.update(status="failed", error=str(exc))
        raise
    finally:
        advance("cleanup")
        for ns, name in reversed(created):
            try:
                owned = client.run(["get", "pods", "-n", ns, "--field-selector", "metadata.name=" + name, "-o", "json"])["items"]
                require(not owned or owned[0]["metadata"].get("annotations", {}).get(MARKER) == evidence["runId"], "Cleanup ownership mismatch")
                # Names and ownership are checked; never use a label-based delete.
                if owned:
                    client.run(["delete", "pod", name, "-n", ns, "--ignore-not-found", "--wait=true", "--timeout=30s"], timeout=35, raw=True)
                evidence["cleanup"].append({"namespace": ns, "name": name, "deleted": True})
            except ValidationError as exc:
                evidence["cleanup"].append({"namespace": ns, "name": name, "deleted": False, "error": str(exc)})
        advance(None)
        evidence["totalDurationSeconds"] = round(since - run_started, 3)
        if any(not c["deleted"] for c in evidence["cleanup"]):
            evidence["status"] = "cleanup-failed"
