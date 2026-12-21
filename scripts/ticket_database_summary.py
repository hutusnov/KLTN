"""Recompute paired Train Ticket statistics without pooling distinct resource profiles."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from statistics import median
import sys

from scripts.ticket_groups import DOCS, read, save, check


def summarize(data, archives):
    rows, drift = [], {}
    for t in data["trials"]:
        if not t["case"].startswith("dbgroup-"):
            continue
        name = t["artifact"]
        check(name == f"ticket-{t['case']}-50708995797-1" and t["commit"].startswith("9e1e7ae4")
              and t["first"] == "reference", "Unexpected provenance")
        a, b = [t["stages"][k] for k in ("reference", "selected")]
        labels = t["comparison"]["referenceDrift"]
        check(labels == t["comparison"]["selectedDrift"] and not drift.keys() & labels.keys(), "Drift")
        drift.update(labels)
        archive = archives / ("NetPolGuard-" + name + ".zip")
        rows.append(dict(case=t["case"], sha256=sha256(archive.read_bytes()).hexdigest(),
                         full=a["attempts"], selected=b["attempts"], drift=len(labels),
                         reductionPercent=100 * (1 - b["seconds"] / a["seconds"])))
    check(len(rows) == 8 and {r["case"] for r in rows} ==
          {f"dbgroup-{i}" for i in (1, 2, 3, 4, 5, 6, 7, 9)}, "Incomplete series")
    return dict(groups=rows, directions=Counter(drift.values()),
                full=sum(r["full"] for r in rows), selected=sum(r["selected"] for r in rows),
                medianReductionPercent=median(r["reductionPercent"] for r in rows))


if __name__ == "__main__":
    source, archives, output = map(Path, sys.argv[1:])
    check(not output.exists(), "Fresh output required")
    save(output, summarize(read(source), archives))
