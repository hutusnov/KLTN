"""Keep different runtime methods out of the same paired comparison."""

import hashlib
from collections import defaultdict
from statistics import median

from scripts.score_single_node import check, read

INPUT = "26be186fb7e77fc12ddc8524d6be150ac47c8b39959496c98e224c102fe7e80a"
DRIVER = "6ab575dfb483d0f35aa4d1379ecf161b2ef0507dbcaa1cbb641adf8d26105060"
CONFIG = {
    "attempts": 1,
    "timeoutSeconds": 1.0,
    "retryIntervalSeconds": 0.2,
    "settleSeconds": 0,
    "readinessTimeoutSeconds": 240.0,
    "readinessPollSeconds": 2,
    "probeCpuLimit": "1000m",
}


def verify_block(d):
    for name, digest in [("block.py", DRIVER), ("input.tgz", INPUT)]:
        check(
            hashlib.sha256((d / name).read_bytes()).hexdigest() == digest,
            f"Method changed: {d / name}",
        )
    timeout = read(d / "ssm.json")["timeout"]
    check(timeout in (12100, 14200, 28600), f"Unknown execution limit: {d}")
    return timeout


def verify_pair(d, index, app):
    folder = d / "out" / f"case{index:02}"
    for strategy in ("full-matrix", "change-aware", "restored"):
        for name in ("teastore", "online-boutique"):
            if strategy == "change-aware" and name != app:
                continue
            path = folder / strategy / name / "evidence.json"
            check(
                read(path)["effectiveConfig"] == CONFIG,
                f"Probe configuration changed: {path}",
            )


def strata(entries):
    groups = defaultdict(list)
    for row in entries:
        key = (
            row["profile"],
            row["ssmLimitSeconds"],
            row["application"],
            row["order"][0],
        )
        groups[key].append(row)
    return [
        {
            "profile": s,
            "ssmLimitSeconds": t,
            "application": a,
            "first": first,
            "pairs": len(rows),
            "rounds": sorted({r["round"] for r in rows}),
            "medianReductionPct": median(r["reductionPct"] for r in rows),
        }
        for (s, t, a, first), rows in sorted(groups.items())
    ]
