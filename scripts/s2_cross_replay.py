"""Match separate EC2 campaigns by application, mutation, scale, repeat and relation."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

from scripts.replay_rq1_ec2 import replay
from scripts.s2_decisions import audit, check, decision, read


def compare(previous, full, selected):
    check(previous.keys() == full.keys() == selected.keys(), "Different relation inventories")
    counts = Counter()
    for key, label in previous.items():
        check(label in ("match", "over-permission", "under-permission"), "Missing reference")
        current = full[key]
        observed = selected[key]
        counts["compared"] += 1
        counts["fullChanged"] += current != label
        if observed == "untested":
            counts["skipped"] += 1
            counts["skippedPreviousDrift"] += label != "match"
        else:
            counts["observed"] += 1
            counts["selectedChanged"] += observed != label
            if observed == label:
                counts[label] += 1
    return counts


def cross(previous, roots, scale, rounds):
    audit(roots, rounds)
    totals = defaultdict(Counter)
    seen = set()
    for root in roots:
        for row in read(root / "block.json")["rows"]:
            path = root / ("case%02d" % row["index"])
            if not (path / "verified.json").exists():
                continue
            key = row["key"]
            slot = scale, str(row["round"])
            check((key, slot) not in seen, "Repeated case")
            seen.add((key, slot))
            for app in ("teastore", "online-boutique"):
                before = {rid: values[slot][1] for (target, case, a, rid), values in previous.items()
                          if a == app and target + "/" + case == key}
                full, selected = [decision(read(path / strategy / app / "report.json"))[1]
                                  for strategy in ("full-matrix", "change-aware")]
                totals[key].update(compare(before, full, selected))
    check(len(seen) == 18 * rounds and len(totals) == 18, "Missing cases")
    combined = Counter()
    for counts in totals.values():
        combined.update(counts)
    return dict(byCase=totals, total=combined)


if __name__ == "__main__":
    source, *args = sys.argv[1:]
    i = args.index("--medium")
    prior = replay(Path(source), return_observations=True)
    result = dict(small=cross(prior, list(map(Path, args[:i])), "small", 5),
                  medium=cross(prior, list(map(Path, args[i+1:])), "medium", 1))
    print(json.dumps(result, indent=2, sort_keys=True))
