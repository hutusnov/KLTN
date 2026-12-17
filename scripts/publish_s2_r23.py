"""Publish the two small S2 rounds collected on 17 December 2026."""
import argparse
import csv
from pathlib import Path
from scripts.summarize_s2 import check, describe, published_row, read, save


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
    summary = {k: v for k, v in data.items() if k not in ("missing", "pairs")}
    save(folder / "summary.json", dict(summary, missingInThisBatch=len(data["missing"]), byRound=by_round))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("result", type=Path)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    publish(read(args.result), args.folder)
