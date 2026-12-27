"""Offline sizing for two concurrent applications. Never provision a cluster."""
from pathlib import Path
import sys

from netpolguard.runtime.core import Flow
from netpolguard.runtime.safety import assess
from scripts.prepare_s2 import FULL, S2, prepare_sizes, check, digest, export, save

LARGE = {"teastore": 11, "online-boutique": 6}


def cost(data, ids, attempts):
    tam = data["tam"]
    counts = {x["metadata"]["name"]: x["spec"].get("replicas", 1)
              for x in data["app"]["items"] if x["kind"] == "Deployment"}
    helpers = sum(n for k, n in counts.items() if k.startswith("npg-"))
    inventory = {w["id"]: range(counts[w["name"]]) for w in tam["workloads"]}
    flows = [Flow(r["source"], r["destination"], r["port"], r["protocol"])
             for r in tam["relations"] if ids is None or r["id"] in ids]
    check(ids is None or len(flows) == len(ids), "Invalid relation selection")
    controls = [data["controls"]["listenerSource"]] if flows else []
    budget = assess(tam, inventory, flows, attempts, controls, controls_enabled=True)
    return dict(applicationPods=sum(counts.values())-helpers, helperPods=helpers,
                probePods=budget["probePods"], primary=budget["measurementAttempts"],
                controls=budget["controlAttemptsUpperBound"], withinProbeLimits=budget["accepted"])


def summarize(plan):
    apps = plan["inputs"]
    count = plan["config"]["attempts"]
    full = {k: cost(v, None, count) for k, v in apps.items()}
    base = sum(r["applicationPods"] + r["helperPods"] for r in full.values())
    rows = {}
    for key, case in plan["cases"].items():
        selected = {k: cost(v, case["selected"][k], count) for k, v in apps.items()}
        for strategy, budgets in ((FULL, full), (S2, selected)):
            check(sum(b["primary"] for b in budgets.values()) == count * case["plannedAttempts"][strategy],
                  "Planner and runtime budgets differ")
        target = case["app"]
        check(not case["fallback"] and all(r["primary"] == 0 for k, r in selected.items() if k != target),
              "Unexpected cross-application selection")
        rows[key] = selected[target]
    return dict(runtimeExecuted=False, inputDigest=digest(apps), orderSource="medium",
                scheduleDigest=digest(plan["schedule"]), rounds=len(plan["schedule"]) // len(rows),
                full=full, s2ByCase=rows, residentPods=base,
                fullPeakExcludingSystem=base + sum(b["probePods"] for b in full.values()),
                fullPrimaryPerRound=len(rows)*sum(b["primary"] for b in full.values()),
                selectedPrimaryPerRound=sum(b["primary"] for b in rows.values()))


if __name__ == "__main__":
    plan = prepare_sizes("large", LARGE, "medium")
    output = summarize(plan)
    if len(sys.argv) == 3:
        export(plan, Path(sys.argv[2]))
    save(Path(sys.argv[1]), output)
