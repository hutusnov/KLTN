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


def same_context(first, second):
    return all(first.get(key) is not None and first[key] == second.get(key)
               for key in ("originalInventory", "policySnapshotSha256", "controlInventory", "controlConfig"))
