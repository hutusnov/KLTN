"""Compare the same Train Ticket changes in both strategy orders, one vote per group."""
from hashlib import sha256
from math import isfinite
from pathlib import Path
from statistics import median
import sys

from scripts.ticket_order import compare, audit, check, read, save
from scripts.ticket_groups import DOCS

CASES = tuple(f"dbgroup-{i}" for i in (1, 2, 3, 4, 5, 6, 7, 9))


def elapsed(t):
    value = t["elapsed"]
    check(isfinite(value) and value > 0 and abs(t["end"] - t["start"] - value) < 0.1,
          "Inconsistent command duration")
    return value


def stats(pairs):
    check(len(pairs) == len(CASES) and {p["case"] for p in pairs} == set(CASES), "Incomplete series")
    for p in pairs:
        a, b = p["times"]
        check([a["first"], b["first"]] == ["reference", "selected"], "Order")
        for t in (a, b):
            check(all(isfinite(t[k]) and t[k] > 0 for k in ("full", "selected")), "Invalid time")
            t["savingPercent"] = 100 * (1 - t["selected"] / t["full"])
        p["differencePoints"] = b["savingPercent"] - a["savingPercent"]
        p["combinedPercent"] = 100 * (1 - (a["selected"] + b["selected"]) / (a["full"] + b["full"]))
    return dict(referenceFirstMedian=median(p["times"][0]["savingPercent"] for p in pairs),
                selectedFirstMedian=median(p["times"][1]["savingPercent"] for p in pairs),
                pairedDifferenceMedianPoints=median(p["differencePoints"] for p in pairs),
                medianCombinedPercent=median(p["combinedPercent"] for p in pairs),
                fasterBoth=sum(all(t["savingPercent"] > 0 for t in p["times"]) for p in pairs),
                pairs=pairs)


def analyze(parent, new):
    old = {t["case"]: t for t in read(DOCS / "ticket-combined-runtime.json")["trials"]}
    previous = {t["case"]: t["sha256"] for t in read(DOCS / "ticket-database-summary.json")["groups"]}
    folders = {read(f / "trial/run.json")["case"]: f for f in new}
    check(len(new) == len(CASES) and set(folders) == set(CASES), "Unexpected folders")
    pairs, nodes = [], set()
    for case in CASES:
        left, right = parent / old[case]["artifact"], folders[case]
        runs = []
        hashes = []
        for folder in (left, right):
            root = folder / "trial"
            row = audit(root, case)
            hashes.append(sha256((parent.resolve().parent / ("NetPolGuard-" + folder.name + ".zip")).read_bytes()).hexdigest())
            node, = read(root / "cluster.json")["nodes"]["items"]
            uid = node["metadata"]["uid"]
            check(uid not in nodes and node["status"]["allocatable"]["cpu"] == "2", "Node")
            nodes.add(uid)
            for stage, info in row["stages"].items():
                check(elapsed(read(root / stage / "synthetic.time.json")) == info["seconds"], stage)
            runs.append(row)
        check(dict(artifact=left.name, **runs[0]) == old[case] and hashes[0] == previous[case], "Reference")
        check(runs[1]["commit"].startswith("40e64dec"), "Revision")
        for key in ("tam", "controls", "before", "after", "open_tam", "opened", "plan", "sequence"):
            path = Path("trial") / (key + ".json")
            check(read(left / path) == read(right / path), key)
        pairs.append(dict(**compare(*runs), artifacts=[left.name, right.name], sha256=hashes,
                          selectedFirstCommit=runs[1]["commit"]))
    return stats(pairs)


if __name__ == "__main__":
    output, parent, *folders = map(Path, sys.argv[1:])
    check(not output.exists(), "Fresh output required")
    save(output, analyze(parent, folders))
