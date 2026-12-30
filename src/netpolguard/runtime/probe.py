"""Socket observations using kubectl exec, with optional dedicated source inventory.

Requires python3 in the selected container. Pod lifecycle lives in dedicated.py.
Failures are inconclusive unless corroborated by the optional Hubble backend.
"""
from dataclasses import asdict
from datetime import datetime, timezone
import ipaddress
import json
import re
import subprocess
import time

from .progress import checkpoint
from .core import ValidationError, plan, require


TCP_SCRIPT = """import socket,sys,json,time,datetime
started=time.monotonic()
start_time=datetime.datetime.now(datetime.timezone.utc).isoformat()
sock=socket.socket(socket.AF_INET6 if ':' in sys.argv[1] else socket.AF_INET,socket.SOCK_STREAM)
sock.settimeout(float(sys.argv[3]))
sock.bind(('::' if ':' in sys.argv[1] else '0.0.0.0',0))
source_port=sock.getsockname()[1]
try:
    sock.connect((sys.argv[1],int(sys.argv[2])))
    result={'outcome':'connected'}
except socket.timeout:
    result={'outcome':'timeout'}
except OSError as exc:
    result={'outcome':'socket-error','errno':exc.errno,'message':str(exc)}
finally:
    sock.close()
result.update(sourcePort=source_port,startedAt=start_time,endedAt=datetime.datetime.now(datetime.timezone.utc).isoformat())
result['durationMs']=round((time.monotonic()-started)*1000,3)
print(json.dumps(result))
"""

DATAGRAM_SCRIPT = """import socket,sys,json,time,datetime,secrets
started=time.monotonic()
start_time=datetime.datetime.now(datetime.timezone.utc).isoformat()
protocol=sys.argv[4]
source_port=0
sock=None
try:
    family=socket.AF_INET6 if ':' in sys.argv[1] else socket.AF_INET
    sock=socket.socket(family,socket.SOCK_DGRAM if protocol=='UDP' else socket.SOCK_STREAM,0 if protocol=='UDP' else 132)
    sock.settimeout(float(sys.argv[3]))
    sock.bind(('::' if family==socket.AF_INET6 else '0.0.0.0',0))
    source_port=sock.getsockname()[1]
    sock.connect((sys.argv[1],int(sys.argv[2])))
    if protocol=='UDP':
        payload=b'netpolguard:'+secrets.token_bytes(24)
        sock.send(payload)
        if sock.recv(4096)!=payload:
            raise OSError('UDP response does not match echo nonce')
    result={'outcome':'connected','resultCode':0}
except socket.timeout:
    result={'outcome':'timeout','resultCode':2}
except OSError as exc:
    result={'outcome':'socket-error','resultCode':3,'errno':exc.errno,'message':str(exc)}
finally:
    if sock is not None: sock.close()
result.update(protocol=protocol,sourcePort=source_port,startedAt=start_time,endedAt=datetime.datetime.now(datetime.timezone.utc).isoformat(),durationMs=round((time.monotonic()-started)*1000,3))
print(json.dumps(result))
"""


class Kubectl:
    def __init__(self, context, kubeconfig=None, executable="kubectl"):
        require(bool(context), "An explicit Kubernetes context is required")
        self.prefix = [executable, "--context", context]
        if kubeconfig:
            self.prefix += ["--kubeconfig", str(kubeconfig)]

    def run(self, args, timeout=30, ndjson=False, raw=False):
        try:
            result = subprocess.run(self.prefix + args, capture_output=True, text=True,
                                    encoding="utf-8", timeout=timeout)
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise ValidationError(f"kubectl execution failed: {exc}") from exc
        require(result.returncode == 0, f"kubectl failed: {result.stderr.strip()}")
        if raw:
            return result.stdout
        try:
            if ndjson:
                return [json.loads(line) for line in result.stdout.splitlines() if line.strip()]
            return json.loads(result.stdout)
        except json.JSONDecodeError as exc:
            raise ValidationError("kubectl returned invalid JSON") from exc

    def pods(self, workload):
        selector = ",".join(f"{k}={v}" for k, v in sorted(workload["podSelector"].items()))
        response = self.run(["get", "pods", "-n", workload["namespace"], "-l", selector, "-o", "json"])
        require(isinstance(response, dict) and isinstance(response.get("items"), list), "Invalid PodList")
        items = [p for p in response["items"] if not p["metadata"].get("annotations", {}).get("netpolguard.io/probe-run")]
        require(bool(items), f"No pods found for {workload['id']}")
        pods = []
        for pod in items:
            metadata, status, spec = pod["metadata"], pod.get("status", {}), pod["spec"]
            require(not metadata.get("deletionTimestamp"), "Pod is terminating")
            require(not spec.get("hostNetwork", False), "hostNetwork pods are unsupported")
            require(status.get("phase") == "Running" and any(
                c.get("type") == "Ready" and c.get("status") == "True"
                for c in status.get("conditions", [])), f"Pod {metadata['name']} is not ready")
            address = status.get("podIP", "")
            try:
                ipaddress.ip_address(address)
            except ValueError as exc:
                raise ValidationError("Missing or invalid Pod IP") from exc
            pods.append({"name": metadata["name"], "namespace": workload["namespace"],
                         "uid": metadata["uid"], "ip": address,
                         "node": spec.get("nodeName", ""),
                         "containers": sorted(c["name"] for c in spec["containers"]),
                         "labels": metadata.get("labels", {}),
                         "restarts": {c["name"]: c.get("restartCount", 0)
                                      for c in status.get("containerStatuses", [])}})
        return sorted(pods, key=lambda p: p["uid"])

    def tcp(self, source, destination, port, timeout, container):
        return self.run(["exec", "-n", source["namespace"], source["name"], "-c", container,
                         "--", "python3", "-c", TCP_SCRIPT, destination["ip"], str(port), str(timeout)],
                        timeout=timeout + 15)

    def transport(self, source, destination, port, timeout, container, protocol):
        require(protocol in ("UDP", "SCTP"), "Unsupported transport")
        return self.run(["exec", "-n", source["namespace"], source["name"], "-c", container,
                         "--", "python3", "-c", DATAGRAM_SCRIPT, destination["ip"], str(port), str(timeout), protocol],
                        timeout=timeout + 15)

    def policy_drop(self, source, destination, port, result):
        """Match the exact socket tuple and probe window on either involved node."""
        for node in sorted({source["node"], destination["node"]}):
            require(bool(node), "Pod node is missing")
            response = self.run(["get", "pods", "-n", "kube-system", "-l", "k8s-app=cilium",
                                 "--field-selector", f"spec.nodeName={node}", "-o", "json"])
            agents = response.get("items", [])
            require(len(agents) == 1, f"Expected one Cilium agent on {node}")
            events = self.run(["exec", "-n", "kube-system", agents[0]["metadata"]["name"],
                               "-c", "cilium-agent", "--", "hubble", "observe",
                               "--server", "unix:///var/run/cilium/hubble.sock",
                               "--since", result["startedAt"], "--until", result["endedAt"],
                               "--from-ip", source["ip"], "--to-ip", destination["ip"],
                               "--from-port", str(result["sourcePort"]), "--to-port", str(port),
                               "--protocol", result.get("protocol", "TCP").lower(), "--verdict", "DROPPED",
                               "--drop-reason-desc", "POLICY_DENIED", "--last", "100", "--output", "json"],
                              ndjson=True)
            for event in events:
                if matches_policy_drop(event, source, destination, port, result):
                    return event
        return None


def matches_policy_drop(event, source, destination, port, result):
    """Validate returned data as well as CLI filters; reject stale/unrelated drops."""
    flow = event.get("flow", {})
    protocol = result.get("protocol", "TCP")
    tcp = flow.get("l4", {}).get(protocol, {})
    ip = flow.get("IP", {})
    try:
        timestamp = re.sub(r"\.(\d+)", lambda m: "." + m[1][:6].ljust(6, "0"), flow["time"])
        stamp = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        start = datetime.fromisoformat(result["startedAt"])
        end = datetime.fromisoformat(result["endedAt"])
        in_window = start <= stamp <= end
    except (KeyError, ValueError, TypeError):
        return False
    return (in_window and flow.get("verdict") == "DROPPED"
            and flow.get("drop_reason_desc") == "POLICY_DENIED"
            and ip.get("source") == source["ip"] and ip.get("destination") == destination["ip"]
            and tcp.get("source_port") == result["sourcePort"] and tcp.get("destination_port") == port
            and (protocol != "TCP" or (tcp.get("flags", {}).get("SYN") is True and not tcp.get("flags", {}).get("ACK", False)))
            and flow.get("source", {}).get("pod_name") == source["name"]
            and flow.get("source", {}).get("namespace") == source["namespace"]
            and flow.get("destination", {}).get("pod_name") == destination["name"]
            and flow.get("destination", {}).get("namespace") == destination["namespace"])


def probe(tam, client, context, timeout=2.0, attempts=2, container=None, policy_verdicts=False, selected=None, analysis=None,
          sources=None, trial_interval=0):
    require(0 < timeout <= 30, "timeout must be in (0, 30]")
    require(type(attempts) is int and 1 <= attempts <= 5, "attempts must be in 1..5")
    require(0 <= trial_interval <= 30, "trial interval must be in 0..30")
    expected = plan(tam)
    if selected is not None:
        require(all(flow in expected and expected[flow] == allowed for flow, allowed in selected.items()), "Invalid selected flows")
        expected = selected
    started = time.monotonic()
    inventory = {w["id"]: client.pods(w) for w in tam["workloads"]}
    # Overlapping selectors make source/destination intent ambiguous.
    uids = [p["uid"] for pods in inventory.values() for p in pods]
    require(len(uids) == len(set(uids)), "Workload selectors overlap")
    oam = {"apiVersion": "netpolguard/v1alpha1", "kind": "ObservedAccessMatrix", "observations": []}
    if analysis is not None:
        oam["analysis"] = analysis
    evidence = {"context": context, "startedAt": datetime.now(timezone.utc).isoformat(),
                "tamScope": tam.get("scope", "all-workloads"),
                "inventory": inventory, "attempts": attempts, "timeoutSeconds": timeout,
                "policyVerdicts": policy_verdicts, "samples": []}
    if analysis is not None:
        evidence["analysis"] = analysis
    for index, flow in enumerate(expected):
        checkpoint("probeWindow", index, len(expected))
        samples = []
        for source in (sources or inventory)[flow.source]:
            selected = container or (source["containers"][0] if len(source["containers"]) == 1 else None)
            for destination in inventory[flow.destination]:
                if source["uid"] == destination["uid"]:
                    continue  # Same-pod traffic does not test inter-pod policy.
                for attempt in range(attempts):
                    checkpoint()
                    if attempt and trial_interval:
                        time.sleep(trial_interval)
                    sample = {**asdict(flow), "sourcePod": source["uid"], "destinationPod": destination["uid"],
                              "container": selected, "attempt": attempt + 1}
                    try:
                        require(selected in source["containers"], "Choose an existing source container explicitly")
                        if flow.protocol == "TCP":
                            result = client.tcp(source, destination, flow.port, timeout, selected)
                        else:
                            require(hasattr(client, "transport"), "Transport backend unavailable")
                            result = client.transport(source, destination, flow.port, timeout, selected, flow.protocol)
                        require(isinstance(result, dict) and result.get("outcome") in
                                ("connected", "timeout", "socket-error"), "Invalid probe response")
                        sample.update(result)
                        sample['rawOutcome'] = result['outcome']
                        sample.setdefault("resultCode", {"connected": 0, "timeout": 2, "socket-error": 3}[result["outcome"]])
                        if policy_verdicts and result["outcome"] in ("timeout", "socket-error"):
                            verdict = client.policy_drop(source, destination, flow.port, result)
                            if verdict:
                                sample.update(outcome="policy-denied", resultCode=1, policyVerdict=verdict)
                    except ValidationError as exc:
                        sample.update(outcome="execution-error", resultCode=4, message=str(exc))
                    samples.append(sample)
        evidence["samples"].extend(samples)
        checkpoint("probeWindow", index+1, len(expected))
        # One success disproves a deny intent; an allow intent needs all samples.
        successes = [s["outcome"] == "connected" for s in samples]
        connected = bool(samples) and (all(successes) if expected[flow] else any(successes))
        denied_samples = [s["outcome"] == "policy-denied" for s in samples]
        denied = bool(samples) and (any(denied_samples) if expected[flow] else all(denied_samples))
        detail = ("All replica pairs connected" if all(successes) else "At least one forbidden connection succeeded") if connected else (
            "No distinct Pod pair available" if not samples else
            "Some attempts failed; see evidence. Timeout/refusal alone is not a policy-deny verdict")
        if denied:
            detail = "Policy-deny verdict matched to probe socket and time window; see evidence"
        oam["observations"].append({**asdict(flow), "status": "allowed" if connected else "denied" if denied else "error", "detail": detail})
    # Do not trust a matrix spanning a rollout or changing labels/IPs.
    try:
        after = {w["id"]: client.pods(w) for w in tam["workloads"]}
        require(inventory == after, "Pod inventory changed during probing")
        evidence["inventoryStable"] = True
    except ValidationError as exc:
        evidence["inventoryStable"] = False
        for row in oam["observations"]:
            row.update(status="error", detail=str(exc))
    evidence["durationSeconds"] = round(time.monotonic() - started, 3)
    return oam, evidence
