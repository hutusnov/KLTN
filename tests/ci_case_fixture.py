"""Synthetic evidence for the fixed three-case CI suite."""
from scripts.run_s2_lab import EXPECTED


def report_for(case):
    labels = EXPECTED[case]
    code = int(case != "baseline")
    relations = []
    for rid, label in labels.items():
        source = rid.removesuffix("-to-api")
        intent = "deny" if source == "outsider" else "allow"
        observed = {"match": intent, "over-permission": "allow", "under-permission": "deny"}[label]
        probes = []
        for replica in (1, 2):
            pid = f"{source}-{replica}"
            probes.append(dict(probeId=pid, source=dict(uid=source), destination=dict(uid=f"api-{replica}"),
                               observed=observed, attempts=[dict(probeId=pid, number=i,
                               outcome="timeout" if observed == "deny" else "connected",
                               checks=dict(workloadsReady=True, policySettled=True, controlsHealthy=True,
                                           listenerVerified=True)) for i in (1, 2, 3)]))
        relations.append(dict(relationId=rid, source=source, destination="api", port=8080, protocol="TCP",
                              expected=intent, classification=label, probes=probes))
    return dict(exitCode=code, executionMode="runtime", runtimeExecuted=True, runtimeStatus="complete",
                strategy="full-matrix", issues=[], orchestration=dict(exitCode=code), relations=relations,
                summary=dict(totalRelations=3, fullyObservedRelations=3, untested=0, inconclusive=0,
                             plannedProbes=6, attemptCount=18,
                             **{k: list(labels.values()).count(k) for k in ("match", "over-permission", "under-permission")}))
