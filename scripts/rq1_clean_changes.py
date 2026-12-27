"""Separate relation-level false alarms from alerts on clean changes."""
from collections import Counter
from pathlib import Path
import sys

from scripts.audit_rq1_reference import ROOT, audit, confirm, load, save
from scripts.replay_rq1_ec2 import case_audit, check, replay, role_metrics, stability


def summarize(observations):
    stability(observations)
    cases = case_audit(observations)
    counts = Counter()
    by_case = cases["cases"]
    for key, row in by_case.items():
        if not row["expectedAlert"]:
            counts["cleanCases"] += 1
            counts["cleanCasesWithAnyAlert"] += int(row["alerts"] > 0)
            counts["cleanTrials"] += row["trials"]
            counts["cleanTrialsWithAlert"] += row["alerts"]
    for (changed, case, app, relation), repeats in observations.items():
        clean = not by_case[changed + "/" + case]["expectedAlert"]
        prefix = "clean" if clean else "fault"
        counts[prefix + "RelationUnits"] += 1
        for expected, actual in repeats.values():
            if expected == "match":
                counts[prefix + "NegativeTrials"] += 1
                counts[prefix + "FalseAlerts"] += int(actual != "match")
    return dict(counts=counts, **cases)


def verified(packet, source):
    labels, report = audit(packet, source)
    record = load(ROOT.parents[2] / "research-design/rq1-r008.json")
    confirmed = confirm(report, record)
    saved = load(ROOT.parent / "rq1-reference-confirmed.json")
    check(confirmed == {k: v for k, v in saved.items() if k != "replay"}, "Reference changed")
    rows = replay(source, reviewed=labels, return_observations=True)
    check(len(rows) == 18 * 48 and role_metrics(rows) == saved["replay"]["metricsByApplicationRole"],
          "Unexpected relation counts")
    result = summarize(rows)
    check(len(result["cases"]) == 18 and all(v["trials"] == 10 for v in result["cases"].values()),
          "Incomplete cases")
    return dict(scope="EC2-18", runtimeExecuted=False, referenceCommit=confirmed["referenceCommit"],
                inputSha256=confirmed["inputSha256"], **result)


if __name__ == "__main__":
    packet, source, output = map(Path, sys.argv[1:])
    save(output, verified(packet, source))
