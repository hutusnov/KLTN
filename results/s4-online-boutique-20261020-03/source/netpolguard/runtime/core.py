"""Pure TAM validation, finite probe universe, and OAM comparison.

The closed-world default applies only to declared destination endpoints.
An observation error or absent observation must never count as a denied flow.
"""
from collections import Counter
from dataclasses import asdict, dataclass


class ValidationError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise ValidationError(message)


def fields(value, required, optional=()):
    require(isinstance(value, dict), "Expected a mapping")
    require(set(required) <= value.keys(), f"Missing fields: {set(required) - value.keys()}")
    require(value.keys() <= set(required) | set(optional), "Unknown fields in document")


def name(value):
    require(isinstance(value, str) and bool(value.strip()), "Identifiers must be nonempty strings")
    return value


def endpoint(value):
    fields(value, ("port", "protocol"))
    require(type(value["port"]) is int and 1 <= value["port"] <= 65535, "Port must be an integer in 1..65535")
    require(value["protocol"] in ("TCP", "UDP", "SCTP"), "Unsupported protocol")
    return value["port"], value["protocol"]


@dataclass(frozen=True, order=True)
class Flow:
    source: str
    destination: str
    port: int
    protocol: str

    @classmethod
    def parse(cls, row):
        fields(row, ("source", "destination", "port", "protocol"))
        port, protocol = endpoint({k: row[k] for k in ("port", "protocol")})
        return cls(name(row["source"]), name(row["destination"]), port, protocol)


def plan(tam):
    fields(tam, ("apiVersion", "kind", "workloads", "allow"), ("scope",))
    scope = tam.get("scope", "all-workloads")
    require(scope in ("all-workloads", "inter-workload"), "scope must be all-workloads or inter-workload")
    require(tam["apiVersion"] == "netpolguard/v1alpha1" and tam["kind"] == "TargetAccessMatrix", "Invalid TAM version or kind")
    require(isinstance(tam["workloads"], list) and bool(tam["workloads"]), "workloads must be a nonempty list")
    inventory = {}
    for workload in tam["workloads"]:
        fields(workload, ("id", "namespace", "podSelector", "endpoints"))
        identifier = name(workload["id"])
        name(workload["namespace"])
        require(identifier not in inventory, "Duplicate workload id")
        selector = workload["podSelector"]
        require(isinstance(selector, dict) and bool(selector), "podSelector must contain labels")
        for key, value in selector.items():
            name(key)
            require(isinstance(value, str), "Selector values must be strings")
        require(isinstance(workload["endpoints"], list), "endpoints must be a list")
        endpoints = [endpoint(e) for e in workload["endpoints"]]
        require(len(endpoints) == len(set(endpoints)), "Duplicate endpoint")
        inventory[identifier] = endpoints
    # By default retain self-workload flows: distinct replicas may communicate.
    # An explicit inter-workload oracle excludes these relations from its scope.
    universe = {Flow(src, dst, port, protocol) for src in inventory
                for dst, endpoints in inventory.items() for port, protocol in endpoints
                if scope == "all-workloads" or src != dst}
    require(bool(universe), "No destination endpoints declared")
    require(isinstance(tam["allow"], list), "allow must be a list")
    allowed = [Flow.parse(row) for row in tam["allow"]]
    require(len(allowed) == len(set(allowed)), "Duplicate allow flow")
    require(set(allowed) <= universe, "Allowed flow references an unknown workload or destination endpoint")
    return {flow: flow in allowed for flow in sorted(universe)}


def compare(expected, oam, analysis=None):
    fields(oam, ("apiVersion", "kind", "observations"), ("analysis",))
    require(oam.get("analysis") == analysis, "OAM analysis does not match this plan; use the same TAM and snapshots")
    require(oam["apiVersion"] == "netpolguard/v1alpha1" and oam["kind"] == "ObservedAccessMatrix", "Invalid OAM version or kind")
    require(isinstance(oam["observations"], list), "observations must be a list")
    observed = {}
    for row in oam["observations"]:
        fields(row, ("source", "destination", "port", "protocol", "status"), ("detail",))
        flow = Flow.parse({key: row[key] for key in ("source", "destination", "port", "protocol")})
        require(flow in expected, "Observation outside the planned universe")
        require(flow not in observed, "Duplicate observation")
        require(row["status"] in ("allowed", "denied", "error"), "Invalid observation status")
        require(isinstance(row.get("detail", ""), str), "detail must be a string")
        observed[flow] = row
    results = []
    for flow, allowed in expected.items():
        row = observed.get(flow, {"status": "missing"})
        status = row["status"]
        if status in ("missing", "error"):
            classification = "Inconclusive"
        elif (status == "allowed") == allowed:
            classification = "Match"
        else:
            classification = "Over-Restrictive" if allowed else "Over-Permissive"
        results.append({**asdict(flow), "expected": "allowed" if allowed else "denied",
                        "observed": status, "classification": classification,
                        "detail": row.get("detail", "")})
    counts = Counter(row["classification"] for row in results)
    exit_code = 2 if counts["Inconclusive"] else (1 if counts["Over-Permissive"] or counts["Over-Restrictive"] else 0)
    report = {"strategy": "full-matrix", "planned": len(expected), "observed": len(observed),
            "summary": {key: counts[key] for key in ("Match", "Over-Permissive", "Over-Restrictive", "Inconclusive")},
            "exitCode": exit_code, "results": results}
    if analysis is not None:
        report.update(strategy=analysis["strategy"], analysis=analysis,
                      scope=analysis["scope"], noProbeRequired=not expected)
    return report
