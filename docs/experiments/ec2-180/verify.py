"""Check exported EC2 aggregates using only Python's standard library."""
import csv
import hashlib
import json
import math
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent
CASES = {"peer-mismatch", "extra-peer", "equivalent-peer", "port-mismatch",
         "protocol-mismatch", "missing-rule", "extra-open-rule", "target-mismatch",
         "missing-app-policy"}
APPS = {"teastore", "online-boutique"}


def require(ok, context):
    if not ok:
        raise ValueError(context)


def verify(rows, summary):
    expected = {(p, str(n), a, c) for p in ("small", "medium")
                for n in range(1, 6) for a in APPS for c in CASES}
    keys = {(r["profile"], r["round"], r["application"], r["case"]) for r in rows}
    require(len(rows) == len(keys) and keys == expected, "Missing or duplicate pair")
    require(summary["independentReview"] == "pending", "Review status changed")
    for r in rows:
        for method in ("full_", "change_"):
            require(int(r[method+"controls"]) == 5*int(r[method+"attempts"]), "Controls")
            require(math.isfinite(float(r[method+"seconds"])) and float(r[method+"seconds"]) > 0, "Time")
        for field, pct in [("seconds","reductionPct"), ("attempts","probeReductionPct")]:
            value = 100 * (1-float(r["change_"+field])/float(r["full_"+field]))
            require(math.isclose(value, float(r[pct]), abs_tol=1e-9), (r["case"], field))
    for p in ("small", "medium"):
        data = [r for r in rows if r["profile"] == p]
        profile = summary["profiles"][p]
        for app in ("all", "teastore", "online-boutique"):
            group = [r for r in data if app=="all" or r["application"] == app]
            ref = profile["all"] if app=="all" else profile["applications"][app]
            savings = median(float(r["reductionPct"]) for r in group)
            require(math.isclose(savings, ref["medianTimeReductionPct"]), "Median")
            for method in ("full","change"):
                for field in ("tp","fp","fn","tn","untested","wrongDirection","over","under","attempts","controls"):
                    total = sum(int(r[method+"_"+field]) for r in group)
                    require(total == ref[method][field], (p,app,method,field))
            print(p, app, len(group), f"{savings:.2f}%", ref["full"]["attempts"], ref["change"]["attempts"])


if __name__ == "__main__":
    for line in (ROOT/"SHA256SUMS").read_text().splitlines():
        digest, name = line.split()
        require(Path(name).name == name and hashlib.sha256((ROOT/name).read_bytes()).hexdigest() == digest, name)
    with (ROOT/"pairs.csv").open(encoding="utf8",newline="") as f:
        verify(list(csv.DictReader(f)),json.loads((ROOT/"summary.json").read_bytes()))
    print("OK - 180 pairs, preliminary labels")
