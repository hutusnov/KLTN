"""Count dedicated Pod creations separately from connection attempts in S2."""
import csv
from pathlib import Path
import sys

from scripts.audit_paired_identity import identity
from scripts.audit_probe_placement import inspect_data
from scripts.s2_endpoint_identity import FULL, S2, audit, check


def measure(e, tam, seen, active):
    nodes = inspect_data(e, tam, seen)
    check(len(nodes) == int(active), "Unexpected placement")
    if not active:
        check(not e.get("samples"), "Unexpected samples")
        return 0, 0
    ids = e["selection"]["relationIds"]
    subset = dict(tam, relations=[r for r in tam["relations"] if r["id"] in ids])
    pods, attempts = identity(e, subset)
    check(pods == sum(nodes.values()), "Placement count")
    return pods, attempts


def replay(parent):
    seen, rows = set(), {}

    def observe(medium, order, stage, app, e, tam):
        key = ("medium" if medium else "small", order["round"], order["index"], order["key"])
        group = rows.setdefault(key, {})
        active = stage == FULL or key[-1].split("/")[0] == app
        group[stage, app] = measure(e, tam, seen, active)

    result = list(audit(parent, complete=True, observe=observe))
    check(len(result) == len(rows) == 180 and len(seen) == 720, "Pair coverage")
    for key, group in rows.items():
        values = [sum(group[stage, app][i] for app in ("teastore", "online-boutique"))
                  for i in (0, 1) for stage in (FULL, S2)]
        yield (*key, *values)


if __name__ == "__main__":
    rows = list(replay(Path(sys.argv[1])))
    with Path(sys.argv[2]).open("x", newline="", encoding="utf8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["profile", "round", "index", "case", "fullPods", "s2Pods", "fullAttempts", "s2Attempts"])
        writer.writerows(rows)
