"""Recheck policy endpoint membership using archived Pod labels, never OAM verdicts."""
import argparse
from collections import Counter
from pathlib import Path

from scripts.audit_s2_pair import replay_guard
from scripts.prepare_s2 import FULL, S2, prepare, read, resource_key, check, save


def affected(tam, inventory, policies):
    workloads = {w["id"]: w for w in tam["workloads"]}
    check(inventory.keys() == workloads.keys(), "Incomplete inventory")
    picked = set()
    for policy in policies:
        spec = policy["spec"]
        selector = spec["podSelector"]
        check(set(selector) <= {"matchLabels"}, "Unsupported selector")
        labels = selector.get("matchLabels", {})
        for wid, workload in workloads.items():
            pods = inventory[wid]
            check(pods and all(p["namespace"] == workload["namespace"] for p in pods), "Missing or misplaced Pod")
            if workload["namespace"] != policy["metadata"]["namespace"]:
                continue
            if any(labels.items() <= p["labels"].items() for p in pods):
                for direction in spec["policyTypes"]:
                    endpoint = {"Ingress": "destination", "Egress": "source"}[direction]
                    picked.update(r["id"] for r in tam["relations"] if r[endpoint] == wid)
    return picked


def audit(profile, roots):
    plan = prepare(profile)
    expected = {(r["round"], r["index"]): r for r in plan["schedule"]
                if profile == "small" or r["round"] == 1}
    counts, labels, seen, differences = Counter(), Counter(), set(), []
    for root in roots:
        check(read(root / "before.json") == plan["before"], "Changed baseline")
        for row in read(root / "block.json")["rows"]:
            d = root / ("case%02d" % row["index"])
            if not (d / "verified.json").exists():
                continue
            slot = row["round"], row["index"]
            check(row == expected.pop(slot, None) == read(d / "order.json"), "Unexpected slot")
            case = plan["cases"][row["key"]]
            check(read(d / "after.json") == case["after"], "Changed trial")
            policies = [p for docs in (plan["before"], case["after"]) for p in docs
                        if resource_key(p) == case["resource"]]
            check(policies, "Missing change")
            counts["pairs"] += 1
            for app, data in plan["inputs"].items():
                tam = data["tam"]
                selected = {x["relationId"] for x in read(d / S2 / app / "logical-plan.json")["selectedRelations"]}
                check(selected == set(case["selected"][app]), "Selection changed")
                templates = {x["metadata"]["name"]: x["spec"]["template"]["metadata"]["labels"]
                             for x in data["app"]["items"] if x["kind"] == "Deployment"}
                for strategy in (FULL, S2):
                    evidence = read(d / strategy / app / "evidence.json")
                    if strategy == S2:
                        mode, missing = replay_guard(tam, plan["before"], case["after"], selected, evidence)
                        counts[mode] += 1
                        if missing:
                            differences.append(dict(slot=slot, app=app, strategy=S2, guardMissing=missing))
                        if not selected:
                            continue
                    check(evidence["status"] == "complete" and evidence["inventoryStable"] is True
                          and evidence["runId"] not in seen, "Invalid inventory")
                    seen.add(evidence["runId"])
                    inventory = evidence["originalInventory"]
                    for w in tam["workloads"]:
                        template = templates[w["name"]]
                        for pod in inventory[w["id"]]:
                            counts["podObservations"] += 1
                            labels.update(k for k, v in pod["labels"].items() if template.get(k) != v)
                            labels.update(template.keys() - pod["labels"].keys())
                    logical = affected(tam, inventory, policies)
                    counts[strategy] += 1
                    if logical != selected:
                        differences.append(dict(slot=slot, app=app, strategy=strategy,
                                                omitted=sorted(logical-selected), extra=sorted(selected-logical)))
    check(not expected, "Incomplete schedule")
    return dict(profile=profile, counts=dict(counts), labelDifferences=dict(labels), differences=differences)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("profile", choices=("small", "medium"))
    p.add_argument("output", type=Path)
    p.add_argument("roots", nargs="+", type=Path)
    args = p.parse_args()
    save(args.output, audit(args.profile, args.roots))
