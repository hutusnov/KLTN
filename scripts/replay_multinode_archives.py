"""Verify the seven archived placement runs without accessing Kubernetes."""
from collections import Counter
import hashlib
from pathlib import Path
import sys
import tempfile
import zipfile

from scripts.audit_probe_placement import inspect
from scripts.audit_multinode import audit
from scripts.prepare_s2 import check, read, save

DOCS = Path(__file__).resolve().parents[1] / "docs/experiments"


def verify(folder):
    expected = read(DOCS / "multinode-archives.json")
    check(len(expected) == 7, "Expected seven archived runs")
    totals, runs, seen = Counter(), {}, set()
    for name, meta in expected.items():
        path = folder / name
        check(hashlib.sha256(path.read_bytes()).hexdigest() == meta["sha256"], "Archive mismatch " + name)
        counts = Counter()
        with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(path) as z:
            root = Path(tmp)
            check(len(z.namelist()) == len(set(z.namelist())) and
                  all(root.resolve() in (root / entry).resolve().parents for entry in z.namelist()),
                  "Invalid archive paths")
            z.extractall(root)
            trial = root / "trial"
            check(read(trial / "run.json")["commit"] == meta["commit"], "Unexpected revision")
            result = audit(trial / "inputs", trial)
            check(result["allMatched"] and result == read(root / "replay.json") == read(trial / "summary.json"),
                  "Historical replay mismatch " + name)
            for layout, stages in result["stages"].items():
                for stage, full in stages.items():
                    if "guard" in full:
                        counts["emptyChecks"] += 1
                    for mode, row in (("full", full), ("s2", full.get("s2"))):
                        if row is None:
                            continue
                        base = trial / layout / (stage if mode == "full" else stage + "-guard")
                        counts["probePods"] += sum(inspect(base, seen).values())
                        counts[mode + "Runs"] += 1
                        counts[mode + "Attempts"] += row["mainAttempts"]
                        counts["controls"] += row["controlAttempts"]
                        for label in row["observed"].values():
                            counts[mode + "/" + label] += 1
            check(counts["fullAttempts"] == result["mainAttempts"], "Incorrect stage totals")
        runs[name.split("-")[-2]] = dict(counts)
        totals.update(counts)
    check(len(seen) == totals["fullRuns"] + totals["s2Runs"] == 42 and totals["emptyChecks"] == 2,
          "Incomplete trial inventory")
    return dict(runtimeExecuted=False, runs=runs, totals=dict(totals))


if __name__ == "__main__":
    result = verify(Path(sys.argv[1]))
    save(Path(sys.argv[2]), result)
    print(result["totals"])
