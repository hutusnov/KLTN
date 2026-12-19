"""Separate fixed-order readiness and probe-window differences without correcting time."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from zipfile import ZipFile
from statistics import median

from scripts.score_synthetic_study import DOCS, check, read


def durations(evidence, elapsed):
    stages = evidence["stageSeconds"]
    values = dict(workload=stages["workloadReadiness"], policy=stages["probeReadinessAndPolicy"],
                  window=stages["probeWindow"])
    check(math.isfinite(elapsed) and elapsed > 0 and
          all(math.isfinite(v) and v >= 0 for v in values.values()) and
          values["window"] > 0 and sum(values.values()) <= elapsed,
          "Invalid stage timings")
    return dict(cli=elapsed, **values)


def rows(directory):
    results = read(DOCS / "synthetic-study-results.json")
    index = {(r["layout"], r["case"]): r for r in results}
    check(len(index) == len(results) == 20, "Incomplete study")
    for item in read(DOCS / "synthetic-study-manifest.json"):
        layout, case = item["layout"], item["case"]
        record = index.pop((layout, case))
        path = directory / item["archive"]
        check(hashlib.sha256(path.read_bytes()).hexdigest() == item["sha256"], "Archive mismatch")
        row = dict(layout=layout, case=case)
        with ZipFile(path) as z:
            for name, prefix in (("reference", "full"), ("selected", "s2")):
                data = json.loads(z.read(f"trial/{name}/synthetic/evidence.json"))
                timing = json.loads(z.read(f"trial/{name}/synthetic.time.json"))
                check(timing["elapsed"] == record["seconds"][name], "CLI mismatch")
                if name == "reference":
                    end = timing["end"]
                else:
                    check(timing["start"] >= end, "Unexpected order")
                attempts = len(data.get("samples", []))
                check(attempts == record["comparison"][name.replace("reference", "full") + "Attempts"],
                      "Attempt mismatch")
                row[prefix + "_attempts"] = attempts
                if not attempts:
                    check(name == "selected" and record["status"] == "not-run", "Unexpected empty stage")
                    row[prefix + "_cli"] = timing["elapsed"]
                    continue
                for key, value in durations(data, timing["elapsed"]).items():
                    row[prefix + "_" + key] = value
        yield row
    check(not index, "Missing archive")


def grouped(data):
    for count in sorted({r["s2_attempts"] for r in data} - {0}):
        group = [r for r in data if r["s2_attempts"] == count]
        yield count, len(group), *(median(100 * (1 - r["s2_" + k] / r["full_" + k]) for r in group)
                                    for k in ("cli", "window"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    data = list(rows(args.directory))
    with args.output.open("x", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(max(data, key=len)), lineterminator="\n")
        writer.writeheader()
        writer.writerows(data)
    for attempts, n, cli, window in grouped(data):
        print(f"{attempts},{n},{cli:.2f},{window:.2f}")
