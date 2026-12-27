"""Audit recorded EndpointSlice membership at two checkpoints per dedicated Pod."""
from collections import Counter, defaultdict
import csv
from pathlib import Path
import sys

from scripts.s2_probe_cost import FULL, audit, check, measure


def snapshot(rows, expected):
    result = {}
    for row in rows:
        uid = row["probeUID"]
        check(uid not in result and uid in expected and expected[uid] == row["originalUID"], "Identity mismatch")
        check(row["sameLabelsNamespaceNode"] is True, "Source differs")
        entries = row["endpointSlices"]
        check(isinstance(entries, list), "Invalid slice inventory")
        states = [entry["conditions"] for entry in entries]
        result[uid] = (bool(entries), row["readyServiceMember"] is not False,
                       any(s.get("ready") is not False for s in states),
                       any(s.get("serving") is not False for s in states))
    check(result.keys() == expected.keys(), "Incomplete snapshot")
    return result


def inspect(e, count, seen):
    names = {(p["namespace"], p["name"]): p["uid"] for pods in e["sourceInventory"].values() for p in pods}
    mapping = {names[m["namespace"], m["probeName"]]: m["originalUID"] for m in e["sourceMapping"]}
    check(len(names) == len(mapping) == len(e["sourceMapping"]) == count and not seen.intersection(mapping),
          "Duplicate or missing probe")
    seen.update(mapping)
    before, after = [snapshot(e["identitySafety"+step], mapping) for step in ("Before", "After")]
    result = Counter(reports=1, probes=count)
    for uid, a in before.items():
        b = after[uid]
        result[("both" if b[0] else "beforeOnly") if a[0] else ("afterOnly" if b[0] else "neither")] += 1
        for i, field in enumerate(("memberNotFalse", "readyNotFalse", "servingNotFalse"), 1):
            result[field] += int(a[i] or b[i])
    return result


def replay(parent):
    groups = defaultdict(Counter)
    runs, probes = set(), set()
    def observe(medium, order, stage, app, e, tam):
        active = stage == FULL or order["key"].split("/")[0] == app
        count, _ = measure(e, tam, runs, active)
        if active:
            groups["medium" if medium else "small", stage, app].update(inspect(e, count, probes))
    pairs = list(audit(parent, complete=True, observe=observe))
    check(len(pairs) == 180 and len(runs) == 720 and sum(g["reports"] for g in groups.values()) == 540,
          "Incomplete S2 coverage")
    for key, g in sorted(groups.items()):
        yield (*key, *(g[k] for k in FIELDS))


FIELDS = ("reports", "probes", "both", "beforeOnly", "afterOnly", "neither",
          "memberNotFalse", "readyNotFalse", "servingNotFalse")

if __name__ == "__main__":
    rows = list(replay(Path(sys.argv[1])))
    with Path(sys.argv[2]).open("x", encoding="utf8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(("profile", "strategy", "app", *FIELDS))
        writer.writerows(rows)
