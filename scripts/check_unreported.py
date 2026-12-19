"""Compare declared and applied snapshots with the same TAM and pinned NP-Guard."""
import json
from pathlib import Path
import sys

from netpolguard.probe_planner.relation_pilot import plan_relations
from scripts.compare_synthetic_lab import compare
from scripts.run_overlap_retry import inputs


def cases(split):
    f = inputs(split, True)
    yield "declared", f
    plan = plan_relations(f["tam"], f["before"]["items"], f["applied"]["items"], f["tam"])
    yield "applied", dict(f, after=f["applied"], static_labels=f["expectedApplied"], plan=plan)


if __name__ == "__main__":
    binary, out = map(Path, sys.argv[1:])
    result = compare(binary.resolve(), out, cases)
    for row in result["rows"]:
        f = dict(cases(row["layout"] == "split"))[row["case"]]
        row["selected"] = f["plan"]["selected"]
    (out / "comparison.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")
