"""Compare replayed full observations with pinned NP-Guard predictions."""
import argparse
from collections import Counter
import json
from pathlib import Path

from scripts.compare_synthetic_lab import compare
from scripts.replay_rq1_ec2 import metrics, score
from scripts.replay_synthetic_study import check, collect, generate, read

DOCS = Path(__file__).resolve().parents[1] / "docs/experiments"


def compare_rows(predictions, observations):
    def keyed(rows):
        index = {(r["layout"], r["case"]): r for r in rows}
        check(len(index) == len(rows), "Duplicate trial")
        return index

    expected, observed = keyed(predictions), keyed(observations)
    totals, cases, layouts = Counter(), {}, {}
    for layout in ("single", "split"):
        for case, files in generate(layout == "split"):
            key = layout, case
            check(key in expected and key in observed, "Missing trial")
            predicted = expected.pop(key)["drift"]
            comparison = observed.pop(key)["comparison"]
            actual = comparison["referenceDrift"]
            ids = {r["id"] for r in files["tam"]["relations"]}
            check(len(ids) == comparison["fullAttempts"] == 9, "Incomplete reference")
            check(predicted.keys() <= ids and actual.keys() <= ids, "Unknown relation")
            counts = score({k: predicted.get(k, "match") for k in ids},
                           {k: actual.get(k, "match") for k in ids})
            totals.update(counts)
            cases.setdefault(case, Counter()).update(counts)
            layouts.setdefault(layout, Counter()).update(counts)
    check(not expected and not observed, "Unexpected trial")
    return dict(mainEvaluationEligible=False, reference="NP-Guard", strategy="full-matrix",
                allRelations=metrics(totals),
                byCase={k: metrics(v) for k, v in cases.items()},
                byLayout={k: metrics(v) for k, v in layouts.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("archives", "binary", "out"):
        parser.add_argument(k, type=Path)
    args = parser.parse_args()
    static = compare(args.binary.resolve(), args.out)
    check(static["rows"] == read(DOCS / "npguard-synthetic.json")["rows"], "Static inputs changed")
    measured = collect(args.archives, read(DOCS / "synthetic-study-manifest.json"))
    check(measured == read(DOCS / "synthetic-study-results.json"), "Runtime evidence changed")
    result = compare_rows(static["rows"], measured)
    with (args.out / "scores.json").open("x", encoding="utf8") as stream:
        stream.write(json.dumps(result, indent=2) + "\n")
