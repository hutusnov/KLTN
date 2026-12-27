"""Compare logical plans against previously measured full-matrix classifications."""
import argparse
import csv
from pathlib import Path

from scripts.compare_scaled_plans import compare
from scripts.score_single_node import check, read


def replay(snapshot):
    plans = {(p["profile"], p["application"], p["case"]): p["methods"]
             for size in ("small", "medium") for p in compare(size)}
    seen = set()
    output = []
    for r in read(snapshot / "pairs.json"):
        key = r["profile"], r["application"], r["case"]
        cell = (*key, r["round"])
        check(cell not in seen and r["round"] in range(1,6), cell)
        seen.add(cell)
        methods = plans[key]
        base = snapshot.parent / r["block"] / "out" / f"case{r['index']:02}"
        drift, picked = [], []
        for app, full in methods["full"]["apps"].items():
            report = read(base/"full-matrix"/app/"report.json")
            check(report["runtimeStatus"] == "complete" and report["strategy"] == "full-matrix", base)
            labels = {item["relationId"]: item["classification"] for item in report["relations"]}
            check(len(labels) == len(report["relations"]) and sorted(labels) == full["relations"], base)
            check(set(labels.values()) <= {"over-permission", "under-permission", "match"}, base)
            selected = methods["direct"]["apps"][app]["relations"]
            picked.extend(app + "/" + rid for rid in selected)
            drift.extend(app + "/" + rid for rid, value in labels.items() if value != "match")
            oam = read(base/"change-aware"/app/"oam.json")
            check(sorted({p["relationId"] for p in oam["plan"]}) ==
                  methods["namespace"]["apps"][app]["relations"], base)
        for plan, actual in [("full","full"), ("namespace","change")]:
            check(methods[plan]["attempts"] == r[actual]["attempts"], base)
        output.append(dict(profile=key[0], application=key[1], case=key[2], round=r["round"],
                           full=r["full"]["attempts"], namespace=r["change"]["attempts"],
                           planned=methods["direct"]["attempts"], selected=" ".join(sorted(picked)),
                           observedDrift=" ".join(sorted(drift)),
                           omittedDrift=" ".join(sorted(set(drift)-set(picked)))))
    check(len(seen) == len(plans)*5 == 180, "Incomplete grid")
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rows = replay(args.snapshot)
    with args.output.open("x", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for size in ("small", "medium"):
        group = [r for r in rows if r["profile"] == size]
        print(size, *(sum(r[k] for r in group) for k in ("full","namespace","planned")),
              sum(len(r["observedDrift"].split()) for r in group),
              sum(len(r["omittedDrift"].split()) for r in group))
