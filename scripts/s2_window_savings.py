"""Decompose paired probe-window savings without adding concurrent app windows."""
import csv
import json
from math import isfinite
from pathlib import Path
from statistics import median

DOCS = Path(__file__).resolve().parents[1] / "docs/experiments"


def load():
    with (DOCS / "s2-medium-stages.csv").open(encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def window(row, method):
    total, main, controls = (
        float(row[f"{method}_{stage}Seconds"]) for stage in ("window", "primary", "controls")
    )
    if not all(isfinite(t) and t >= 0 for t in (total, main, controls)) or main + controls > total + .01:
        raise ValueError("Invalid time partition")
    return total, main, controls, total - main - controls


def summarize(rows):
    if len(rows) != 18 or len({r["case"] for r in rows}) != 18:
        raise ValueError("Incomplete or duplicate cases")
    groups = {"teastore": [], "online-boutique": []}
    for i, row in enumerate(rows):
        app = row["case"].split("/")[0]
        if (int(row["index"]) != i or int(row["block"]) != 1 + sum(i >= n for n in (6, 10, 14))
                or row["sameDrifts"] != "True" or app not in groups):
            raise ValueError("Unexpected pair")
        delta = [a - b for a, b in zip(window(row, "full"), window(row, "s2"))]
        if delta[0] <= 0:
            raise ValueError("Cannot attribute nonpositive savings")
        groups[app].append(dict(index=i, block=int(row["block"]),
                                secondsSaved=delta[0], mainSaved=delta[1],
                                controlsSaved=delta[2], residualSaved=delta[3],
                                controlsPct=100 * delta[2] / delta[0]))
    for app, pairs in groups.items():
        if len(pairs) != 9:
            raise ValueError("Unexpected app split")
        shares = [p["controlsPct"] for p in pairs]
        yield dict(app=app, medianSecondsSaved=median(p["secondsSaved"] for p in pairs),
                   medianControlsPct=median(shares), minControlsPct=min(shares),
                   maxControlsPct=max(shares), pairs=pairs)


if __name__ == "__main__":
    print(json.dumps(list(summarize(load())), indent=2, allow_nan=False))
