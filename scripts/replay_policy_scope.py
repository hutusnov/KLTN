"""Recheck S2 after manifests against archived cluster policies without probing."""
import json
import sys
from collections import Counter
from pathlib import Path

from netpolguard.runtime.policy_scope import policy_gap
from scripts.s2_decisions import audit, read, check
from scripts.study_demo import partial_views


def count(roots, rounds):
    pairs = audit(roots, rounds)["pairs"]
    counts = Counter()
    for root in roots:
        for row in read(root / "block.json")["rows"]:
            case = root / ("case%02d" % row["index"])
            if not (case / "verified.json").exists():
                continue
            for app in ("teastore", "online-boutique"):
                path = case / "change-aware" / app
                evidence = read(path / "evidence.json")
                if "policySnapshot" not in evidence:
                    check(evidence["status"] == "not-run", "Missing policy snapshot")
                    counts["notMeasured"] += 1
                    continue
                gap = policy_gap(read(path / "tam.json"), read(case / "after.json"), evidence["policySnapshot"])
                counts["warning" if any(gap.values()) else "aligned"] += 1
    check(sum(counts.values()) == 2 * pairs, "Incomplete replay")
    return dict(counts)


if __name__ == "__main__":
    archives, *args = map(Path, sys.argv[1:])
    i = args.index(Path("--medium"))
    views = partial_views(archives)
    print(json.dumps(dict(kind={k: v["gap"] for k, v in views.items()},
                          small=count(args[:i], 5), medium=count(args[i+1:], 1)), indent=2))
