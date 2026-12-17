"""Publish the two small S2 rounds collected on 17 December 2026."""
import argparse
import csv
from statistics import median
from pathlib import Path
from scripts.summarize_s2 import check, describe, published_row, read, save


def recovery_check(data):
    """Post-hoc descriptive comparison, distinct from the preplanned order analysis."""
    failure, = data["excludedAttempts"]
    split = failure["index"]
    reference = {p["key"]: p for p in data["pairs"] if p["round"] == 2}
    current = sorted((p for p in data["pairs"] if p["round"] == 3), key=lambda p: p["index"])
    check(failure["round"] == 3 and split == failure["verifiedPrefix"] == 12
          and current[split]["key"] == failure["case"], "Retry does not match interrupted case")
    check(len(reference) == len(current) == 18 and set(reference) == {p["key"] for p in current},
          "Different case sets")
    check(len({p["block"] for p in current[:split]}) == len({p["block"] for p in current[split:]}) == 1
          and current[0]["block"] != current[-1]["block"], "Wrong restart boundary")
    groups = {}
    for name, group in (("beforeRestart", current[:split]), ("afterRestart", current[split:])):
        rows = []
        for p in group:
            old = reference[p["key"]]
            check(p["order"] == old["order"][::-1] and p["attempts"] == old["attempts"],
                  "Order or attempt mismatch")
            def delta(strategy):
                return p["strategyWallSeconds"][strategy] - old["strategyWallSeconds"][strategy]
            rows.append(dict(case=p["key"], r2Index=old["index"], r3Index=p["index"],
                             r3First=p["order"][0], fullSeconds=delta("full-matrix"),
                             s2Seconds=delta("change-aware"),
                             reductionPp=p["timeReductionPct"] - old["timeReductionPct"],
                             sameDrift=all(p[k] == old[k] for k in ("referenceDrift", "selectedDrift"))))
        groups[name] = dict(rows=rows, medians={k: median(r[k] for r in rows)
                                              for k in ("fullSeconds", "s2Seconds", "reductionPp")},
                            maxAbsolutePp=max(abs(r["reductionPp"]) for r in rows))
    return groups


def publish(data, folder):
    check(data["profile"] == "small" and len(data["pairs"]) == 36, "Expected 36 small pairs")
    check(len(data["excludedAttempts"]) == 1 and data["excludedAttempts"][0]["index"] == 12,
          "Unexpected interruption")
    folder.mkdir(exist_ok=False)
    by_round = {}
    for n in (2, 3):
        group = [x for x in data["pairs"] if x["round"] == n]
        check([x["index"] for x in group] == list(range(18)) and len({x["key"] for x in group}) == 18,
              "Incomplete round")
        with (folder / f"pairs-r{n}.csv").open("x", newline="", encoding="utf8") as f:
            writer = csv.DictWriter(f, fieldnames=list(published_row(group[0])), lineterminator="\n")
            writer.writeheader()
            writer.writerows(map(published_row, group))
        by_round[str(n)] = describe(group)
    save(folder / "recovery.json", recovery_check(data))
    summary = {k: v for k, v in data.items() if k not in ("missing", "pairs")}
    save(folder / "summary.json", dict(summary, missingInThisBatch=len(data["missing"]), byRound=by_round))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("result", type=Path)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    publish(read(args.result), args.folder)
