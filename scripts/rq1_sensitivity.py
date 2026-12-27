"""Offline sensitivity analysis of the comparator, never a new runtime measurement."""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import sys

from netpolguard.diff import compare
from scripts.demo_rq1 import replay
from scripts.score_single_node import check, read


def experiment(tam, original):
    base = compare(tam, original)
    check(not base["issues"] and base["summary"]["coverage"] == 1, "Incomplete original")
    target = next(r for r in base["relations"] if r["protocol"] == "TCP"
                  and r["expected"] == "allow" and r["classification"] == "match")
    key = target["relationId"]
    ids = {p["probeId"] for p in target["probes"]}
    labels = {r["relationId"]: r["classification"] for r in base["relations"]}
    outcomes = {}
    for variant, outcome, failed in (
        ("qualifiedTimeout", "timeout", None),
        ("listenerFailed", "timeout", "listenerVerified"),
        ("networkControlFailed", "timeout", "controlsHealthy"),
        ("connectionRefused", "refused", None),
    ):
        oam = deepcopy(original)
        for trial in oam["attempts"]:
            if trial["probeId"] in ids:
                check(trial["outcome"] == "connected" and all(trial["checks"].values()), key)
                trial.update(outcome=outcome, reason="simulation")
                if failed:
                    trial["checks"][failed] = False
        report = compare(tam, oam)
        check(not report["issues"], variant)
        result = {r["relationId"]: r["classification"] for r in report["relations"]}
        outcomes[variant] = result[key]
        check(result == {**labels, key: result[key]}, "Other relation changed")
    return dict(runId=base["runId"], relation=key, probes=len(ids), outcomes=outcomes)


def analyze(path):
    replay(path)
    results = []
    for row in read(path):
        for app in ("teastore", "online-boutique"):
            results.append(dict(app=app, changed=row["app"], case=row["case"],
                                **experiment(row["tams"][app], row["oams"][app])))
    return dict(runtimeExecuted=False, simulations=[
        dict(variant=k, counts=dict(Counter(r["outcomes"][k] for r in results)))
        for k in results[0]["outcomes"]], inputs=results)


if __name__ == "__main__":
    result = analyze(Path(sys.argv[1]))
    with Path(sys.argv[2]).open("x", encoding="utf8") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
