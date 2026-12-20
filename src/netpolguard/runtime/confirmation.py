"""A single bounded full confirmation for an otherwise clean partial observation."""


def remaining(report, evidence):
    summary = report["summary"]
    if not (report["orchestration"]["exitCode"] == report["exitCode"] == 3
            and report["runtimeExecuted"] and evidence["status"] == "complete"
            and evidence.get("inventoryStable") and summary["match"] > 0
            and summary["untested"] > 0
            and summary["match"] + summary["untested"] == summary["totalRelations"]
            and summary["fullyObservedRelations"] == summary["match"]):
        return None
    budget = evidence["safetyBudget"]
    cleanup = evidence.get("cleanup", [])
    if not (budget["accepted"] and budget["scopeEnforced"] and budget["includesControlTraffic"]
            and len(cleanup) == budget["probePods"] > 0 and all(p["deleted"] for p in cleanup)):
        return None
    limits = (budget["maxProbePods"] - budget["probePods"],
              budget["maxMeasurementAttempts"] - budget["measurementAttempts"],
              budget["maxTotalAttempts"] - budget["totalAttemptsUpperBound"])
    return limits if min(limits) > 0 else None


def _persistent_endpoints(evidence):
    """Ignore temporary probe Pods and compare only stable workload and control endpoints."""
    nodes = evidence["barrierBefore"]
    if not nodes or nodes != evidence["barrierAfter"] or evidence.get("inventoryStable") is not True:
        return None
    pods = [p for group in evidence["originalInventory"].values() for p in group]
    pods.extend(evidence["controlInventory"])
    expected = {p["uid"]: p["node"] for p in pods}
    if not expected or len(expected) != len(pods) or not all(expected):
        return None
    found = {}
    for node in nodes:
        for item in node["endpoints"]:
            uid = item["podUID"]
            if uid not in expected:
                continue
            if (uid in found or not node["node"] or node["node"] != expected[uid]
                    or not node["agentUID"] or item["revision"] < node["repositoryRevision"]
                    or any(type(item[k]) is not int or item[k] <= 0 for k in ("identity", "endpointId"))):
                return None
            found[uid] = (node["node"], node["agentUID"], item["endpointId"], item["identity"])
    return found if found.keys() == expected.keys() else None


def same_context(first, second):
    if not all(first.get(key) is not None and first[key] == second.get(key)
               for key in ("originalInventory", "policySnapshotSha256", "controlInventory", "controlConfig")):
        return False
    try:
        original = _persistent_endpoints(first)
        return original is not None and original == _persistent_endpoints(second)
    except (KeyError, TypeError, AttributeError):
        return False
