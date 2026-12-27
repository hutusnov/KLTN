"""Paired small-scale order diagnostics. Never sum concurrently measured applications."""
import argparse
import csv
import math
from pathlib import Path
from statistics import median

from scripts.s2_order_sensitivity import FULL, S2
from scripts.s2_target_costs import analyze, check


def contrasts(rows, rounds):
    cases = {}
    for row in rows:
        if row["round"] not in rounds:
            continue
        case = cases.setdefault(row["case"], {})
        check(row["round"] not in case, "Duplicate case and round")
        check(row["first"] in (FULL, S2), "Unknown order")
        case[row["round"]] = row
    check(len(cases) == 18, "Incomplete cases")
    for key, data in sorted(cases.items()):
        check(set(data) == set(rounds), "Missing round")
        result = dict(case=key, rounds="-".join(map(str, rounds)))
        for first, prefix in ((FULL, "fullFirst"), (S2, "s2First")):
            group = [r for r in data.values() if r["first"] == first]
            check(len(group) in (2, len(rounds) - 2), "Unbalanced order")
            result[prefix + "Count"] = len(group)
            for field in ("branch", "window", "readiness"):
                values = []
                for r in group:
                    a, b = r["full"][field], r["s2"][field]
                    check(all(math.isfinite(v) and v >= 0 for v in (a, b)), "Invalid duration")
                    if field == "readiness":
                        values.append(a - b)
                    else:
                        check(min(a, b) > 0, "Empty measurement")
                        values.append(100 * (1 - b / a))
                result[prefix + field.title()] = median(values)
        yield result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("roots", type=Path, nargs=6)
    args = parser.parse_args()
    rows = analyze(*args.roots, include_order=True)
    with args.output.open("x", encoding="utf8", newline="") as stream:
        writer = None
        for rounds in ((1, 2, 3, 4, 5), (1, 2, 4, 5)):
            records = list(contrasts(rows, rounds))
            if writer is None:
                writer = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator="\n")
                writer.writeheader()
            writer.writerows(records)
            for app in ("teastore", "online-boutique"):
                group = [r for r in records if r["case"].startswith(app + "/")]
                check(len(group) == 9, app)
                for metric in ("Branch", "Window", "Readiness"):
                    x = [r["fullFirst" + metric] for r in group]
                    y = [r["s2First" + metric] for r in group]
                    print(len(rounds), app, metric, *(round(v, 3) for v in (
                        median(x), median(y), median(a-b for a, b in zip(x, y)), min(x+y))))
