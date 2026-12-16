"""Reconstruct S3 pilot observations and replay current planners, without runtime execution."""
import argparse
from collections import Counter
from datetime import datetime
import hashlib
import json
from pathlib import Path

from netpolguard.probe_planner import build_plan
from scripts.score_single_node import check, read

ROOT = Path(__file__).resolve().parents[1]


def timestamp(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def matches(row, event, pods):
    tcp = event.get("l4", {}).get("TCP", {})
    flags = tcp.get("flags", {})
    if not (event.get("verdict") == "DROPPED" and event.get("drop_reason_desc") == "POLICY_DENIED"
            and flags.get("SYN") is True and not flags.get("ACK")
            and tcp.get("source_port") == row["sourcePort"] and tcp.get("destination_port") == row["port"]
            and timestamp(row["startedAt"]) <= timestamp(event["time"]) <= timestamp(row["endedAt"])):
        return False
    for side, ip in (("source", "sourceIP"), ("destination", "ip")):
        pod = pods[row[side]]
        if not (event["IP"][side] == row[ip] == pod["ip"] and event[side]["pod_name"] == pod["name"]
                and event[side]["namespace"] == pod["namespace"]):
            return False
    return True


def measure(folder, tam, desired, repeats):
    check(read(folder / "desired.json")["items"] == desired, folder)
    record = read(folder / "measurement.json")
    check(record["identityAndPolicyStable"] and record["attemptsPerRelation"] == repeats, folder)
    events = read(folder / "hubble.json")
    pods = {p["name"]: p for p in read(folder / "barrier.json")["pods"]}
    for w in tam["workloads"]:
        check(w["id"] == w["name"] and pods[w["name"]]["namespace"] == w["namespace"], w["id"])
    for phase in ("listenerControlsBefore", "listenerControlsAfter"):
        controls = record[phase]
        check(len(controls) == 6 and all(c["outcome"] == "connected" and c["payload"] == "fixture-ok"
                                         and c["ip"] == "127.0.0.1" for c in controls), folder)
    observed, counts = {}, Counter()
    check(len(record["samples"]) == repeats * len(tam["relations"]), folder)
    for r in tam["relations"]:
        rows = [x for x in record["samples"] if x["relationId"] == r["id"]]
        check(sorted(x["attempt"] for x in rows) == list(range(1, repeats+1)), folder)
        states = set()
        for x in rows:
            check(all(x[k] == r[k] for k in ("source", "destination", "port")) and r["protocol"] == "TCP"
                  and x["sourceIP"] == pods[r["source"]]["ip"] and x["ip"] == pods[r["destination"]]["ip"], folder)
            hits = [i for i, event in enumerate(events) if matches(x, event, pods)]
            check(hits == x["policyDropEventIndices"], folder)
            if x["outcome"] == "connected" and x.get("payload") == "fixture-ok" and not hits:
                value = "allow"
            elif x["outcome"] == "timeout" and hits:
                value = "deny"
            else:
                raise ValueError(f"Insufficient evidence in {folder}")
            counts[value] += 1
            states.add(value)
        check(len(states) == 1, folder)
        observed[r["id"]] = states.pop()
    check(observed == record["observations"], folder)
    return observed, counts


def replay(corpus, spec, observed):
    tam = corpus["tam"]
    drift = {r["id"]: "over-permission" if observed[r["id"]] == "allow" else "under-permission"
             for r in tam["relations"] if observed[r["id"]] != r["expected"]}
    result = {"id": spec["id"], "family": spec["family"], "observedDrift": drift}
    for strategy, rule in (("S1", "namespace-endpoints-v1"), ("S2", "relation-endpoints-v1")):
        plan = build_plan(tam, "change-aware", corpus["baseline"], spec["after"], tam, selection_rule=rule)
        selected = {r["relationId"] for r in plan["selectedRelations"]}
        result[strategy] = {"selected": sorted(selected), "missed": sorted(drift.keys() - selected),
                            "fallback": plan["fallbackReason"]}
    return result


def audit(root):
    summary = read(root / "summary.json")
    for filename, key in (("corpus-frozen.json", "corpusFileSha256"), ("runner-source.py", "scriptSha256")):
        check(hashlib.sha256((root / filename).read_bytes()).hexdigest() == summary[key], filename)
    corpus = read(root / "corpus-frozen.json")
    check(corpus == read(ROOT / "benchmarks/mutations/v2/corpus.json") and summary["passed"]
          and not summary["detectorExecuted"] and not summary["mainEvaluationEligible"], root)
    tam = corpus["tam"]
    intent = {r["id"]: r["expected"] for r in tam["relations"]}
    api = {r["id"]: r["exitCode"] for r in summary["apiChecks"]}
    check(len(api) == len(summary["apiChecks"]) == len(corpus["cases"]) == 25, root)
    rows, rejected, probes, baselines = [], [], Counter(), Counter()

    def baseline(path, repeats):
        labels, counts = measure(path, tam, corpus["baseline"], repeats)
        check(labels == intent, path)
        baselines.update(counts)

    for name in ("baseline-1", "baseline-2", "baseline-3", "final-baseline"):
        baseline(root / name, 3)
    for spec in corpus["cases"]:
        name = spec["id"]
        check((api[name] == 0) == spec["expected"]["apiValid"], name)
        if api[name]:
            rejected.append(name)
            continue
        baseline(root / name / "restored-baseline", 1)
        actual, counts = measure(root / name / "mutant", tam, spec["after"], 3)
        probes.update(counts)
        row = replay(corpus, spec, actual)
        row["agreesWithDraft"] = {k: row["observedDrift"].get(k, "match") for k in intent} == spec["expected"]["labels"]
        rows.append(row)
    totals = {}
    for strategy in ("S1", "S2"):
        totals[strategy] = {"selected": sum(len(r[strategy]["selected"]) for r in rows),
                            "missed": sum(len(r[strategy]["missed"]) for r in rows),
                            "fallback": dict(Counter(r[strategy]["fallback"] for r in rows if r[strategy]["fallback"]))}
    return {"runtimeExecutedByReplay": False, "mainEvaluationEligible": False, "startedAt": summary["startedAt"],
            "apiRejected": rejected, "baselineAttempts": baselines, "mutationAttempts": probes,
            "mutationRelations": len(rows)*len(intent), "drift": Counter(v for r in rows for v in r["observedDrift"].values()),
            "plans": totals, "cases": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    data = audit(args.source)
    with args.output.open("x", encoding="utf8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
