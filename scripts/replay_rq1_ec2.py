"""Replay the current comparator on archived full-matrix OAMs, provisional labels or a separate review sensitivity analysis."""
import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import tarfile

from netpolguard.diff import compare
from scripts.score_single_node import check, read

ROOT = Path(__file__).resolve().parents[1] / "docs/experiments/ec2-180"


def metrics(c):
    tp, fp, fn, tn = (c[k] for k in ("tp", "fp", "fn", "tn"))
    return {**c, "precision": tp / (tp + fp) if tp + fp else None,
            "recall": tp / (tp + fn) if tp + fn else None,
            "f1": 2 * tp / (2 * tp + fp + fn) if tp + fp + fn else None,
            "falsePositiveRate": fp / (fp + tn) if fp + tn else None}


def score(expected, actual):
    check(actual.keys() == expected.keys(), "Incomplete relation set")
    counts = Counter(dict.fromkeys(("tp", "fp", "fn", "tn", "wrongDirection", "over", "under"), 0))
    for key, value in actual.items():
        label = expected[key]
        for x in (label, value):
            check(x in ("match", "over-permission", "under-permission"), "Unqualified observation")
        if value == "match":
            counts["tn" if label == "match" else "fn"] += 1
        else:
            counts["over" if value == "over-permission" else "under"] += 1
            counts["fp" if label == "match" else "tp"] += 1
            counts["wrongDirection"] += label != "match" and value != label
    return counts


def role_metrics(observations):
    """Separate form coverage from the unchanged application's assumed reference."""
    groups = {"changed": Counter(), "other": Counter()}
    for (changed, case, app, relation), trials in observations.items():
        counts = groups["changed" if app == changed else "other"]
        counts.update(score({k: v[0] for k, v in trials.items()},
                            {k: v[1] for k, v in trials.items()}))
    return {name: metrics(counts) for name, counts in groups.items()}


def stability(observations):
    slots = {(profile, str(i)) for profile in ("small", "medium") for i in range(1, 6)}
    counts, drift = defaultdict(Counter), Counter()
    for (changed, case, app, relation), records_by_slot in sorted(observations.items()):
        check(set(records_by_slot) == slots, "Missing scale or round")
        labels, values = zip(*records_by_slot.values())
        check(len(set(labels)) == 1, "Reference changed across repeats")
        group = counts["changed" if changed == app else "other"]
        group["units"] += 1
        group["unstable"] += len(set(values)) > 1
        group["alwaysCorrect"] += all(v == labels[0] for v in values)
        group[labels[0]] += 1
        if labels[0] != "match":
            drift[app + "/" + relation] += 1
    return {"byApplicationRole": dict(counts), "referenceDriftUnits": dict(drift)}


def case_audit(observations):
    """Count alerts per trial and exact agreement over all repeats of each case."""
    cases = defaultdict(lambda: defaultdict(dict))
    for (changed, case, app, relation), records in observations.items():
        for slot, pair in records.items():
            cases[changed + "/" + case][slot][app, relation] = pair
    totals = Counter(dict.fromkeys(("tp", "fp", "fn", "tn", "exact"), 0))
    results = {}
    for key, trials in sorted(cases.items()):
        baseline = None
        exact = alerts = 0
        for pairs in trials.values():
            expected = {k: v[0] for k, v in pairs.items()}
            actual = {k: v[1] for k, v in pairs.items()}
            score(expected, actual)
            if baseline is None:
                baseline = expected
            check(expected == baseline, "Changed reference or missing relation")
            positive = any(x != "match" for x in expected.values())
            alert = any(x != "match" for x in actual.values())
            totals[("tp" if positive else "fp") if alert else ("fn" if positive else "tn")] += 1
            alerts += alert
            exact += expected == actual
        totals["exact"] += exact
        results[key] = {"expectedAlert": positive, "trials": len(trials),
                        "alerts": alerts, "exact": exact}
    return {"byTrial": metrics(totals), "cases": results}


def destination_scope(spec, baseline, tam):
    policy, = [p for p in baseline["items"] if
               "/".join((p["kind"], p["metadata"]["namespace"], p["metadata"]["name"]))
               == spec["mutation"]["resource"]]
    selector = policy["spec"]["podSelector"]
    check(set(selector) == {"matchLabels"} and selector["matchLabels"], "Unsupported selector")
    targets = {w["id"] for w in tam["workloads"]
               if w["namespace"] == policy["metadata"]["namespace"]
               and selector["matchLabels"].items() <= w["matchLabels"].items()}
    check(targets, "Missing baseline destination")
    return {r["id"] for r in tam["relations"] if r["destination"] in targets}


def replay(source, *, reviewed=None, cases_only=False, by_destination=False, return_observations=False):
    from netpolguard.mutations.corpus import digest
    used = set()
    from scripts.replay_s2_ec2 import APPS, INPUT, match_archive, records
    hashes = {p: read(ROOT / (p + "-archives.json"))["archives"] for p in ("small", "medium")}
    with (ROOT / "pairs.csv").open(encoding="utf8") as f:
        rows = list(csv.DictReader(f))
    check(len(rows) == len({(r["block"], r["index"]) for r in rows}) == 180, "Pair count")
    groups, runs, total = defaultdict(Counter), set(), Counter()
    scopes = defaultdict(Counter)
    observations = defaultdict(dict)
    for row in rows:
        app, case, block = row["application"], row["case"], row["block"]
        folder = source / block
        name = "case%02d" % int(row["index"])
        match_archive(folder / "input.tgz", INPUT)
        with tarfile.open(folder / "input.tgz") as archive:
            spec, = [x for x in json.load(archive.extractfile(app + "/cases.json")) if x["id"] == case]
            tams = {a: json.load(archive.extractfile(a + "/tam.json")) for a in APPS}
            if by_destination:
                baseline = json.load(archive.extractfile(app + "/baseline.json"))
                scope = destination_scope(spec, baseline, tams[app])
                check(scope, "No relation at baseline destination")
        path = folder / name / "data.tar.xz"
        match_archive(path, hashes[row["profile"]][block][name])
        saved = records(path, "out/" + name + "/")
        counts = Counter()
        archived = Counter()
        if reviewed is not None:
            key = (app, spec["afterSha256"])
            check(key in reviewed and digest([p for p in saved["after.json"]
                  if p["kind"] == "NetworkPolicy" and p["metadata"]["namespace"] == "kltn-s4-" + app
                  and p["metadata"]["name"].startswith("app-")]) == key[1], "Wrong reviewed policy")
            used.add(key)
        for a in APPS:
            prefix = "full-matrix/" + a + "/"
            tam, oam = saved[prefix + "tam.json"], saved[prefix + "oam.json"]
            check(tam == tams[a] and oam["strategy"] == "full-matrix", path)
            report = compare(tam, oam)
            check(not report["issues"] and report["summary"]["coverage"] == 1, path)
            check(report["runId"] not in runs, "Repeated observation")
            runs.add(report["runId"])
            expected = (spec["expected"]["labels"] if a == app else
                        {r["id"]: "match" for r in tam["relations"]})
            actual = {r["relationId"]: r["classification"] for r in report["relations"]}
            archived.update(score(expected, actual))
            if reviewed is not None and a == app:
                expected = reviewed[key]
            counts.update(score(expected, actual))
            for relation, label in expected.items():
                if by_destination:
                    role = "otherApplication" if a != app else (
                        "sameDestination" if relation in scope else "otherDestination")
                    scopes[role].update(score({relation: label}, {relation: actual[relation]}))
                slots = observations[app, case, a, relation]
                slot = row["profile"], row["round"]
                check(slot not in slots, "Duplicate scale and round")
                slots[slot] = label, actual[relation]
        check(all(archived[k] == int(row["full_" + k]) for k in archived), path)
        counts["pairs"] = 1
        groups[case].update(counts)
        total.update(counts)
    if reviewed is not None:
        check(used == reviewed.keys() and len(used) == 18, "Incomplete reviewed case coverage")
    repeat = stability(observations)
    if return_observations:
        return observations
    if by_destination:
        combined = sum(scopes.values(), Counter())
        check(all(combined[k] == total[k] for k in total if k != "pairs"), "Scope mismatch")
        return dict(labels="preliminary" if reviewed is None else "paired-review-pending",
                    runtimeExecuted=False, fullMatrixOams=len(runs),
                    byDestination={k: metrics(v) for k, v in sorted(scopes.items())})
    if cases_only:
        check(len(observations) == 18 * 48, "Incomplete case coverage")
        return {"labels": "preliminary" if reviewed is None else "paired-review-pending",
                "runtimeExecuted": False, **case_audit(observations)}
    return {"labels": "preliminary" if reviewed is None else "paired-review-pending", "runtimeExecuted": False, "fullMatrixOams": len(runs),
            "repeatAudit": repeat, "metricsByApplicationRole": role_metrics(observations),
            "overall": metrics(total), "byMutation": {k: metrics(v) for k, v in sorted(groups.items())}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--cases-only", action="store_true")
    mode.add_argument("--by-destination", action="store_true")
    args = parser.parse_args()
    result = replay(args.source, cases_only=args.cases_only, by_destination=args.by_destination)
    with args.output.open("x", encoding="utf8", newline="") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
