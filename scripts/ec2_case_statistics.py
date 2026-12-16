"""Descriptive, application-stratified case bootstrap of the 180-pair pilot."""
import argparse
import csv
import hashlib
import json
import math
import random
from pathlib import Path
from statistics import median

from scripts.score_single_node import check

ROOT = Path(__file__).resolve().parents[1] / "docs/experiments/ec2-180"
APPS = ("teastore", "online-boutique")
SIZES = ("small", "medium")
CASES = ("equivalent-peer", "extra-open-rule", "extra-peer", "missing-app-policy",
         "missing-rule", "peer-mismatch", "port-mismatch", "protocol-mismatch", "target-mismatch")
SEED = 20261216
REPS = 2000


def percentile(ordered, p):
    pos = p * (len(ordered)-1)
    lo = int(pos)
    return ordered[lo] + (ordered[math.ceil(pos)] - ordered[lo]) * (pos-lo)


def costs(row):
    def pair(field):
        a, b = [float(row[m + "_" + field]) for m in ("full", "change")]
        check(all(math.isfinite(x) and x > 0 for x in (a, b)), field)
        return a-b, 100 * (1-b/a)
    seconds, pct = pair("seconds")
    probes = pair("attempts")[1]
    check(math.isclose(pct, float(row["reductionPct"]), abs_tol=1e-9), "Time reduction")
    check(math.isclose(probes, float(row["probeReductionPct"]), abs_tol=1e-9), "Probe reduction")
    return pct, seconds, probes, pair("maxProbeWindowSeconds")[1]


def clusters(rows):
    groups = {(a, c): [] for a in APPS for c in CASES}
    seen = set()
    for r in rows:
        key = r["application"], r["case"]
        identity = key + (r["profile"], int(r["round"]))
        check(key in groups and r["profile"] in SIZES and int(r["round"]) in range(1, 6)
              and identity not in seen, identity)
        check(r["first"] in ("full-matrix", "change-aware"), "Order")
        seen.add(identity)
        groups[key].append(r)
    check(len(seen) == 180, "Incomplete data")
    for values in groups.values():
        for size in SIZES:
            check(len({r["first"] for r in values if r["profile"] == size}) == 2, "Missing order")
    return groups


def draws():
    rng = random.Random(SEED)
    for _ in range(REPS):
        yield {app: [(app, rng.choice(CASES)) for _ in CASES] for app in APPS}


def counts(rows, method):
    fields = ("tp", "fp", "tn", "fn", "over", "under", "untested", "wrongDirection")
    result = {k: sum(int(r[method + "_" + k]) for r in rows) for k in fields}
    check(sum(result[k] for k in ("tp","fp","tn","fn","untested")) == 48 * len(rows), "Coverage")
    return result


def describe(observed, estimates):
    vals = sorted(observed)
    boot = sorted(estimates)
    lo, hi = percentile(boot, .025), percentile(boot, .975)
    return dict(min=vals[0], q1=percentile(vals,.25), median=median(vals),
                q3=percentile(vals,.75), max=vals[-1], centralPair=vals[len(vals)//2-1:len(vals)//2+1]
                if len(vals)%2 == 0 else [median(vals)],
                bootstrap95=[lo,hi] if lo != hi else None)


def summarize(rows):
    groups = clusters(rows)
    result = dict(seed=SEED, replicates=REPS, preliminary=True, uniqueCases=len(groups), profiles={})
    samples = list(draws())
    for size in SIZES:
        data = {k: [r for r in v if r["profile"] == size] for k,v in groups.items()}
        cached = {k: [costs(r) for r in v] for k,v in data.items()}
        by_app = result["profiles"][size] = {}
        for name in (*APPS, "all"):
            apps = APPS if name == "all" else (name,)
            keys = [k for k in data if k[0] in apps]
            selected = [r for k in keys for r in data[k]]
            metrics = {}
            for i, field in enumerate(("timeReductionPct","secondsSaved","attemptReductionPct","windowReductionPct")):
                observed = [v[i] for k in keys for v in cached[k]]
                boot = [median(v[i] for a in apps for k in sample[a] for v in cached[k]) for sample in samples]
                metrics[field] = describe(observed, boot)
            cases = {}
            for c in CASES:
                group = [r for r in selected if r["case"] == c]
                cases[c] = dict(full=counts(group, "full"), change=counts(group, "change"),
                                medianTimeReductionPct=median(costs(r)[0] for r in group))
            by_app[name] = dict(nCases=len(keys), pairs=len(selected), full=counts(selected, "full"),
                                change=counts(selected, "change"), metrics=metrics, byMutation=cases)
    return result


def generate():
    for line in (ROOT / "SHA256SUMS").read_text().splitlines():
        expected, name = line.split()
        if name == "pairs.csv":
            check(hashlib.sha256((ROOT/name).read_bytes()).hexdigest() == expected, name)
            break
    else:
        raise ValueError("Missing digest")
    with (ROOT / "pairs.csv").open(encoding="utf8") as f:
        return summarize(list(csv.DictReader(f)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    summary = generate()
    with args.output.open("x", encoding="utf8") as f:
        json.dump(summary, f, indent=2, allow_nan=False)
        f.write("\n")
