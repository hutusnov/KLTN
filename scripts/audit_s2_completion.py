"""Audit medium S2 completion without pooling timing across different environments."""
import argparse
import hashlib
from pathlib import Path

from scripts.preflight_s2_medium import SCHEDULE, check, manifest, read
from scripts.summarize_s2 import collect, prepare, save


def record(seen, ids, slots, runs):
    check(len(slots) == len(set(slots)) and not seen.intersection(slots), "Duplicate slot")
    check(all(runs) and len(runs) == len(set(runs)) and not ids.intersection(runs), "Duplicate run")
    seen.update(slots)
    ids.update(runs)


def audit(roots, recovered, bounded=()):
    plan = prepare("medium")
    commit = manifest()["commit"]
    seen, ids, blocks = set(), set(), []
    check(recovered in roots and set(bounded).issubset(roots), "Unknown boundary")
    for root in roots:
        data = (root / "schedule.json").read_bytes().replace(b"\r\n", b"\n")
        check(hashlib.sha256(data).hexdigest() == SCHEDULE, "Different schedule")
        result = collect(plan, [root], recovered=[root] if root == recovered else [],
                         bounded=[root] if root in bounded else [])
        env = result["environment"]
        check(env["git"] == commit, "Different revision")
        slots = [(p["round"], p["index"]) for p in result["pairs"]]
        stages = [root / f"baseline{i}" for i in range(3)]
        for _, i in slots:
            stages.extend(root / f"case{i:02d}" / stage for stage in ("full-matrix", "change-aware", "restored"))
        runs = [read(path / app / "evidence.json")["runId"] for path in stages for app in plan["inputs"]]
        record(seen, ids, slots, runs)
        blocks.append(dict(environment=env, slots=slots, verifiedRuns=len(runs),
                           excluded=result.get("excludedAttempts", []), boundaries=result.get("budgetStops", [])))
    missing = [[r["round"], r["index"]] for r in plan["schedule"] if (r["round"], r["index"]) not in seen]
    return dict(scheduleSha256=SCHEDULE, verifiedPairs=len(seen), uniqueRuns=len(ids),
                missing=missing, blocks=blocks, pooledTiming=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("roots", type=Path, nargs="+")
    parser.add_argument("--recovered", type=Path, required=True)
    parser.add_argument("--bounded", type=Path, action="append", default=[])
    args = parser.parse_args()
    save(args.output, audit(args.roots, args.recovered, args.bounded))
