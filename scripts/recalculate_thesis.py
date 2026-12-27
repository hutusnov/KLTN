"""Recalculate thesis tables from processed evidence using only Python 3.11+."""
from datetime import datetime
import csv
import hashlib
import json
from math import isfinite
from pathlib import Path
from statistics import median
import sys

SMALL = ["s2-small-r1/pairs.csv"] + [f"s2-small-r{'23' if i < 4 else '45'}/pairs-r{i}.csv" for i in range(2, 6)]
FILES = [*SMALL, "ec2-180/pairs.csv", "rq1-reference-confirmed.json", "s2-medium-final/pairs.csv",
         "s2-probe-cost.csv", "s2-control-intervals.csv", "rq3-paired-metrics.json",
         "rq3-ticket-scope.json", "ticket-rule-runtime.json",
         "ticket-balanced.json", "ticket-balanced-manifest.json",
         "ticket-ci-jobs.json", "ticket-ci-stages.json"]


FILES.extend(f"{name}.json" for name in (
    "ledger-outcomes", "ledger-rule-51629531285", "ledger-retrieval-wsl",
    "relay-local", "relay-verified", "relay-observations", "coder-transfer"))


def synthetic(read):
    ledger = {"port-union": "reader-journal-8112", "peer-intersection": "publisher-vault-8112"}
    relay = {"extra-peer": "link-08", "lost-port": "link-06"}
    targets = ledger | relay

    def drift(case):
        direction = "over" if case in ("port-union", "extra-peer") else "under"
        return {targets[case]: direction + "-permission"}

    def verify(case, row):
        v = row["verification"]
        check(row["case"] == case and v["verifiedInTam"] is True and v["apiAccepted"] is True
              and v["drift"] == {}, "Runtime verdict")
        ids = ({f"link-{i:02}" for i in range(1, 10)} if case in relay else
               {f"{a}-{b}-{p}" for a in ("reader", "publisher", "archiver")
                for b in ("journal", "vault") for p in (8111, 8112)})
        for stage in ("open", "baseline", "reference", "patched", "rollback", "restore"):
            r = v["stages"][stage]
            expected = dict.fromkeys(ids, "match")
            if stage in ("reference", "rollback"):
                expected.update(drift(case))
            check(r["labels"] == expected and r["attempts"] == len(ids), case + "/" + stage)
        return v["afterSha256"]

    rules = read("ledger-rule-51629531285.json")["cases"]
    rag = read("ledger-retrieval-wsl.json")
    check(rules.keys() == ledger.keys() and rag["method"] == "retrieval", "Ledger runs")
    runs = {(c, "rule"): verify(c, row) for c, row in rules.items()}
    runs["peer-intersection", "retrieval"] = verify("peer-intersection", rag)
    rows = read("ledger-outcomes.json")
    modes = ("rule", "qwen", "focus", "retrieval")
    check(len(rows) == 8 and {(r["case"], r["method"]) for r in rows} ==
          {(c, m) for c in ledger for m in modes}, "Ledger cases")
    summary = {m: dict(cleanStatic=0, verifiedRuns=0) for m in modes}
    for r in rows:
        c, m = r["case"], r["method"]
        clean = r["targetResolvedStatic"] and not r["newStaticDrift"]
        ran = (c, m) in runs
        check(r["target"] == ledger[c] and r["cleanStatic"] is clean
              and r["verifiedRuntime"] is (True if ran else None) and (not ran or clean), "Ledger labels")
        summary[m]["cleanStatic"] += int(clean)
        summary[m]["verifiedRuns"] += int(ran)

    local = read("relay-local.json")["cases"]
    obs = read("relay-observations.json")
    deployed = read("relay-verified.json")
    check(local.keys() == obs.keys() == relay.keys() and len(deployed) == 2
          and {d["case"] for d in deployed} == relay.keys(), "Relay cases")
    pairs = {}
    for d in deployed:
        c = d["case"]
        digest = verify(c, d)
        candidates = local[c]
        check(set(candidates) == {"rule", "original", "focus", "fixed", "retrieval"}, "Relay methods")
        passed = {m for m, r in candidates.items() if r["passed"]}
        check(len(d["modes"]) == len(passed) and set(d["modes"]) == passed and
              all(candidates[m]["afterSha256"] == digest and not candidates[m]["predictedDrift"]
                  and candidates[m]["target"] == relay[c] for m in passed), "Relay patch")
        comp, records = obs[c]["comparison"], obs[c]["records"]
        full, sel = records["reference"], records["selected"]
        check(obs[c]["case"] == c and comp["referenceDrift"] == comp["selectedDrift"] == drift(c)
              and not any(comp[k] for k in ("staticVsFull", "omittedDrift", "disagreementOnTested", "untested"))
              and full["attempts"] == comp["fullAttempts"] == sel["attempts"] == comp["selectedAttempts"] == 9
              and full["runId"] != sel["runId"], "Relay pair")
        pairs[c] = dict(methods=sorted(passed), fullSeconds=round(full["seconds"], 2),
                        selectedSeconds=round(sel["seconds"], 2),
                        attemptReductionPct=pct(full["attempts"], sel["attempts"]))
    coder = read("coder-transfer.json")["cases"]
    check(coder.keys() == targets.keys(), "Coder cases")
    static = {}
    for c, r in coder.items():
        a = r["snapshot"]
        t = targets[c]
        fixed = t in a["resolvedAlerts"]
        check(a["target"] == t and a["remainingAlerts"] == ([] if fixed else [t])
              and a["resolvedAlerts"] == ([t] if fixed else []) and t not in a["newAlerts"]
              and a["newAlerts"] and a["status"] == "rejected" and r["passed"] is False
              and r["runtimeVerified"] is None, "Coder static only")
        static[c] = dict(targetResolved=fixed, newAlerts=len(a["newAlerts"]))
    return dict(ledger=summary, relay=dict(deployments=len(deployed), cases=pairs), coderStaticOnly=static)


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def pct(full, selected):
    check(isfinite(full) and isfinite(selected) and min(full, selected) > 0, "Invalid measurement")
    return 100 * (1 - selected/full)


def balanced_ticket(data, manifest):
    commit, = data
    batch = data[commit]
    expected = {(f"scale-{size}", order) for size in (10, 25, 50) for order in ("reference", "selected")}
    hashes = {(m["case"], m["first"]): (m["archive"], m["sha256"]) for m in manifest}
    check(batch["balanced"] is True and len(manifest) == 6 and hashes.keys() == expected
          and len(set(hashes.values())) == 6, "Ticket manifest")
    seen = set()
    result = {}
    for t in batch["trials"]:
        case, first = t["case"], t["first"]
        key = case, first
        check(key in expected and hashes[key] == (t["archive"], t["sha256"]) and t["commit"] == commit
              and case == f"scale-{t['applicationPods']}", "Ticket pair")
        expected.remove(key)
        seen.update(t["runIds"])
        stages = t["stages"]
        full, selected = stages["reference"], stages["selected"]
        common = [stages[k] for k in ("open", "baseline", "restore")]
        check(all(x["exitCode"] == 0 and isfinite(x["seconds"]) and x["seconds"] > 0 for x in common)
              and full["exitCode"] == selected["exitCode"] == 1, "Ticket stages")
        cost = sum(x["seconds"] for x in common)
        comp = t["comparison"]
        check(comp["referenceDrift"] == comp["selectedDrift"] == {"r110": "under-permission"}
              and not any(comp[k] for k in ("staticVsFull", "omittedDrift", "disagreementOnTested"))
              and t["selected"] == ["r110", "r150"] and len(comp["untested"]) == 11
              and comp["fullAttempts"] == full["attempts"] and comp["selectedAttempts"] == selected["attempts"],
              "Ticket comparison")
        reduction = pct(full["seconds"], selected["seconds"])
        row, = batch["byFirst"][case][first]
        check(row["archive"] == t["archive"] and row["comparison"] == comp
              and abs(row["reductionPct"] - reduction) < 1e-7, "Ticket reduction")
        result.setdefault(case, {})[first] = dict(fullAttempts=full["attempts"], selectedAttempts=selected["attempts"],
            commandPct=round(reduction, 2), estimatedWithSharedStagesPct=round(
                pct(cost + full["seconds"], cost + selected["seconds"]), 2))
    check(not expected and len(seen) == 30, "Ticket coverage")
    return result


def stamp(text):
    t = datetime.fromisoformat(text)
    check(t.tzinfo is not None, "Missing timezone")
    return t.timestamp()


def job_times(job):
    start, end = stamp(job["started_at"]), stamp(job["completed_at"])
    bounds = []
    for name in ("Create disposable cluster", "Check Train Ticket service connectivity and probe isolation",
                 "Record status and remove cluster"):
        step, = [s for s in job["steps"] if s["name"] == name]
        check(step["conclusion"] == (job["conclusion"] if len(bounds) == 2 else "success"), name)
        bounds.extend((stamp(step["started_at"]), stamp(step["completed_at"])))
    check([start, *bounds, end] == sorted([start, *bounds, end]), "Invalid step order")
    return dict(job=end-start, cluster=bounds[1]-bounds[0], experiment=bounds[3]-bounds[2],
                teardown=bounds[5]-bounds[4])


def ticket_ci(jobs, stages):
    expected = {f"ticket-{case}-{run}-{attempt}"
                for case in ("price-wide", "price-equivalent", "equivalent-peer")
                for run in (50651637186, 50652978078)
                for attempt in ([1, 2] if (case, run) == ("price-equivalent", 50652978078) else [1])}
    failed = "ticket-price-equivalent-50652978078-1"
    rows = stages["seconds"]
    check(len(jobs) == len({job["id"] for job in jobs}) == 7 and set(rows) == expected - {failed}
          and set(stages["failedBeforeMeasurement"]) == {failed}, "CI coverage")
    seen = set()
    for job in jobs:
        case = job["name"].removeprefix("trial (").removesuffix(")")
        key = f"ticket-{case}-{job['run_id']}-{job['run_attempt']}"
        check(key in expected and key not in seen and job["name"] == f"trial ({case})", "CI key")
        seen.add(key)
        times = job_times(job)
        if key == failed:
            check(job["conclusion"] == "failure" and times == stages["failedBeforeMeasurement"][key],
                  "Failed CI job")
            continue
        r = rows[key]
        check(job["conclusion"] == "success" and all(r[k] == v for k, v in times.items()), "CI timestamps")
        check(all(isfinite(v) and v > 0 for v in r.values()) and r["gateProbe"] < r["gateCommand"]
              and r["referenceProbe"] < r["referenceCommand"] and
              sum(r[k] for k in ("submission", "readiness", "gateCommand", "referenceCommand"))
              < r["experiment"], "CI intervals")
    medians = {k: median(r[k] for r in rows.values()) for k in next(iter(rows.values()))}
    check(medians == stages["medianSeconds"], "CI median")
    return dict(completed=len(rows), failedBeforeMeasurement=1,
                medianSeconds={k: round(v, 3) for k, v in medians.items()})


def calculate(root):
    def read(name):
        return json.loads((root / name).read_bytes())

    def rows(name):
        with (root / name).open(encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))

    pairs = rows("ec2-180/pairs.csv")
    labels = read("rq1-reference-confirmed.json")
    check(labels["evaluationEligible"] and len(pairs) == 180, "RQ1 scope")
    keys = {(r["profile"], int(r["round"]), r["application"] + "/" + r["case"]) for r in pairs}
    check(len(keys) == 180 and all(sum(int(r["full_"+k]) for k in ("tp","fp","fn","tn")) == 48
          and int(r["full_untested"]) == 0 for r in pairs), "Incomplete full matrix")
    score = {k: sum(int(r["full_"+k]) for r in pairs)
             for k in ("tp","fp","fn","tn","wrongDirection","over","under")}
    tp, fp, fn, tn = [score[k] for k in ("tp","fp","fn","tn")]
    score.update(precision=tp/(tp+fp), recall=tp/(tp+fn), f1=2*tp/(2*tp+fp+fn),
                 falsePositiveRate=fp/(fp+tn), pairs=len(pairs))
    check(score == labels["replay"]["overall"], "Reference differs")
    result = {"RQ1": score, "S1": {}, "S2": {}}
    for profile, app in sorted({(r["profile"], r["application"]) for r in pairs}):
        group = [r for r in pairs if (r["profile"], r["application"]) == (profile, app)]
        check(len(group) == 45, "S1 coverage")
        result["S1"][profile + "/" + app] = {
            k: round(median(pct(float(r["full_"+k]), float(r["change_"+k])) for r in group), 2)
            for k in ("attempts", "seconds")}
    costs = rows("s2-probe-cost.csv")
    def key(r):
        return (r["profile"], int(r["round"]), r["case"])
    indexed = {key(r): r for r in costs}
    check(len(costs) == 180 and indexed.keys() == keys, "S2 keys")
    controls_raw = rows("s2-control-intervals.csv")
    checks = {key(r): r for r in controls_raw}
    check(len(controls_raw) == len(checks) == 20, "Control count")
    for c in controls_raw:
        if c["first"] == "change-aware":
            duration = sum(float(c[k]) for k in ("fullSeconds", "s2Seconds", "gapSeconds"))
            check(abs(duration - float(c["s2ThenFullSeconds"])) < 1e-5, "Control interval")
        else:
            check(not c["s2ThenFullSeconds"], "Wrong order")
    result["sequentialControls"] = [dict(case=c["case"], profile=c["profile"], round=int(c["round"]),
        seconds=round(float(c["s2ThenFullSeconds"]), 2)) for c in controls_raw if c["s2ThenFullSeconds"]]
    for profile in ("small", "medium"):
        small = profile == "small"
        data = ([dict(r, round=i) for i, path in enumerate(SMALL, 1) for r in rows(path)]
                if small else rows("s2-medium-final/pairs.csv"))
        groups = {}
        alerts = hits = controls = 0
        for r in data:
            r["profile"] = profile
            cost = indexed.pop(key(r))
            check(all(cost[k] == r[k] for k in ("index","fullAttempts","s2Attempts")), "Pair mismatch")
            saving = pct(float(r["fullSeconds"]), float(r["s2Seconds"]))
            check(abs(saving - float(r["reductionPct"])) < 1e-6, "Time mismatch")
            group = r["case"].split("/")[0] if small else r["block"]
            groups.setdefault(group, []).append(saving)
            if small:
                a, b = [json.loads(r[k]) for k in ("referenceDrift","selectedDrift")]
                check(a == b and int(r["untestedCount"]) == 46, "Small comparison")
                alerts += len(a)
                hits += len(b)
                control = not a
            else:
                check(int(r["untested"]) == 46 and int(r["disagreements"]) == 0 and
                      int(r["selectedDrift"]) == int(r["hits"]), "Medium comparison")
                alerts += int(r["reference"])
                hits += int(r["hits"])
                control = not int(r["reference"])
            if control:
                c = checks.pop(key(r))
                check(c["first"] == r["first"] and all(abs(float(c[k])-float(r[k])) < 1e-5
                      for k in ("fullSeconds","s2Seconds")), "Control mismatch")
                controls += 1
        check(len(data) == 90 and len(groups) == (2 if small else 12), "S2 coverage")
        totals = {k: sum(int(r[k]) for r in costs if r["profile"] == profile)
                  for k in ("fullPods","s2Pods","fullAttempts","s2Attempts")}
        result["S2"][profile] = dict(**totals, referenceAlerts=alerts, hits=hits, controls=controls,
            podReductionPct=round(pct(totals["fullPods"],totals["s2Pods"]),2),
            attemptReductionPct=round(pct(totals["fullAttempts"],totals["s2Attempts"]),2),
            medianTimeReductionPct={k:round(median(v),2) for k,v in groups.items()})
    check(not indexed and not checks, "Unmatched pair")
    trials = read("rq3-paired-metrics.json")["results"]
    check(len(trials) == 4 and {(r["application"],r["method"]) for r in trials} ==
          {(a,m) for a in ("catalog","tea") for m in ("rule","model")}, "RQ3 pairs")
    result["RQ3"] = {}
    for t in trials:
        passed = t["apiAccepted"] and t["targetsRestored"] and not t["newInTam"]
        check(passed == t["verifiedInTam"], "RQ3 verification")
        result["RQ3"][t["application"]+"/"+t["method"]] = dict(verifiedInTam=passed,
            persistentOutsideTam=len(t["persistentOutsideTam"]))
    result["synthetic"] = synthetic(read)
    result["ticketCI"] = ticket_ci(read("ticket-ci-jobs.json"), read("ticket-ci-stages.json"))
    result["ticketScale"] = balanced_ticket(read("ticket-balanced.json"), read("ticket-balanced-manifest.json"))
    patches = read("rq3-ticket-scope.json")["cases"]
    actual = read("ticket-rule-runtime.json")["cases"]
    check({t["case"]:(t["patchSha256"],t["oamSha256"]) for t in actual} ==
          {k:(v["patch"],v["separateKindOam"]) for k,v in patches.items() if v["separateKindOam"]},
          "Train Ticket provenance")
    result["ticket"] = dict(staticCandidates=len(patches), reducedKindCases=len(actual),
                            staticResidual={k:v["predictedAfter"] for k,v in patches.items() if v["predictedAfter"]})
    return result


if __name__ == "__main__":
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "data"
    if len(sys.argv) == 1 or (root / "sha256.json").exists():
        manifest = json.loads((root / "sha256.json").read_bytes())
        check(set(manifest) == set(FILES), "File list")
        for name in FILES:
            check(hashlib.sha256((root/name).read_bytes()).hexdigest() == manifest[name], name)
    print(json.dumps(calculate(root), indent=2, sort_keys=True))
