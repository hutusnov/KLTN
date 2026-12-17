"""Publish the two final small pilot rounds separately, after re-auditing each block."""
import argparse
import csv
from pathlib import Path

from scripts.coverage_s2_small import describe, diagnostic
from scripts.prepare_s2 import ROOT, check, prepare, read, save
from scripts.summarize_s2 import collect, published_row


def publish(roots, output):
    plan = prepare("small")
    selected = read(Path(__file__).resolve().parents[1] / "docs/experiments/s2-coverage.json")["selectedByCase"]
    expected = {}
    universe = set()
    for app, data in plan["inputs"].items():
        universe.update(app + "/" + r["id"] for r in data["tam"]["relations"])
        for c in read(ROOT / "extended-candidates-v2" / app / "cases.json"):
            expected[app + "/" + c["id"]] = {app + "/" + k: v for k, v in c["expected"]["labels"].items()}
    output.mkdir()
    for n, root in zip((4, 5), roots, strict=True):
        result = collect(plan, [root])
        pairs = result["pairs"]
        check(len(pairs) == 18 and all(p["round"] == n for p in pairs), "Wrong round")
        diagnostics = {}
        for pair in pairs:
            check(universe.difference(pair["untested"]) == set(selected[pair["key"]]),
                  f"Selection changed for {pair['key']}")
            truth = dict.fromkeys(universe, "match")
            truth.update(expected[pair["key"]])
            diagnostics[pair["key"]] = diagnostic(truth, pair)
        rows = list(map(published_row, pairs))
        with (output / f"pairs-r{n}.csv").open("x", encoding="utf8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        summary = {k: result[k] for k in ("environment", "overall", "byApplication")}
        summary.update(round=n, mainEvaluationEligible=False, comparisons=diagnostics,
                       coverage=describe(universe, pairs))
        save(output / f"summary-r{n}.json", summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("roots", type=Path, nargs=2)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    publish(args.roots, args.output)
