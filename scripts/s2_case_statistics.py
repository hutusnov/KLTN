"""Stratified case-level resampling for measured S2 command time, not CI duration."""
from pathlib import Path
import csv
import json
import sys
from statistics import median

from scripts.ec2_case_statistics import APPS, CASES, REPS, SEED, describe, draws
from scripts.s2_confirmation_pairs import (DOCS, audit_times, by_target, check,
                                           paired_rows, read, report, verified_costs)


def cluster(batches, rounds):
    groups = {(a, c): [] for a in APPS for c in CASES}
    for number, rows, _ in batches:
        by_target(rows)
        for row in rows:
            key = tuple(row["key"].split("/"))
            check(key in groups and number == len(groups[key]) + 1, "Case or round mismatch")
            groups[key].append(row)
    check(all(len(v) == rounds for v in groups.values()), "Incomplete rounds")
    return groups


def sample(groups, keys):
    return [row for key in keys for row in groups[key]]


def distribution(groups, apps, repeat):
    keys = [k for k in groups if k[0] in apps]
    data = sample(groups, keys)
    report(data)  # Validate durations before division.
    samples = [[k for a in apps for k in draw[a]] for draw in draws()] if repeat else []
    result = dict(cases=len(keys), pairs=len(data))
    for field in ("secondsSaved", "savingPct"):
        def value(row):
            delta = row["full"] - row["selected"]
            return delta if field == "secondsSaved" else 100 * delta / row["full"]
        observed = list(map(value, data))
        estimates = [median(map(value, sample(groups, selection))) for selection in samples]
        stats = describe(observed, estimates or [median(observed)])
        result[field] = {k: stats[k] for k in ("min", "q1", "median", "q3", "max", "bootstrap95")}
    return result


def run(sets):
    with (DOCS / "s2-shared-costs.csv").open(encoding="utf8") as f:
        costs = verified_costs(audit_times(sets["small"] + sets["medium"]), csv.DictReader(f))
    expected = read(DOCS / "s2-confirmation-pairs.json")
    output = dict(seed=SEED, smallReplicates=REPS, mediumReplicates=0, preliminary=True)
    for scale, roots in sets.items():
        repeated = scale == "small"
        groups = cluster(paired_rows(scale, roots, costs), 5 if repeated else 1)
        check(report(sample(groups, groups)) == expected[scale]["allPairs"], "Published cost mismatch")
        output[scale] = {a: distribution(groups, (a,), repeated) for a in APPS}
        output[scale]["pooled"] = distribution(groups, APPS, repeated)
    return output


if __name__ == "__main__":
    args = sys.argv[1:]
    split = args.index("--medium")
    print(json.dumps(run(dict(small=list(map(Path, args[:split])),
                              medium=list(map(Path, args[split+1:])))), indent=2))
