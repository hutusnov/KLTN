"""Distinguish overlap of individual TCP attempts from agreement in a three-attempt window."""
from collections import Counter
from datetime import datetime
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

from scripts.replay_source_price import RUN, check, read, save, verify


def count(samples, direct):
    totals = Counter()
    for sample in samples:
        start, end = (datetime.fromisoformat(sample[k]).timestamp() for k in ("startedAt", "endedAt"))
        check(start <= end, "Inverted interval")
        overlap = [x for x in direct if max(start, x["start"]) < min(end, x["end"])]
        outcome = sample["rawOutcome"]
        check(outcome in ("connected", "timeout"), "Unsupported result")
        status = "noOverlap" if not overlap else (
            "agree" if all(x["outcome"] == outcome for x in overlap) else "different")
        totals[outcome + "/" + status] += 1
    return totals


def analyze(folder, tmp):
    evidence = verify(folder, tmp)
    root = tmp / "source-parity/evidence/runtime"
    by_stage = {}
    unrestricted = {}
    for stage, rows in read(root / "source-parity.json").items():
        e = read(root / stage / "evidence.json")
        ips = {p["uid"]: p["ip"] for p in e["originalInventory"]["api"]}
        totals = Counter()
        all_times = Counter()
        for row in rows:
            dest = row["destinationUid"]
            samples = [s for s in e["samples"] if s["sourcePod"] == row["probeUid"] and s["destinationPod"] == dest]
            start, end = (datetime.fromisoformat(row[k]).timestamp() for k in ("windowStart", "windowEnd"))
            log = root / ("client-" + row["source"] + ".txt")
            matched = [x for x in map(json.loads, log.read_text().splitlines())
                      if x["uid"] == row["sourceUid"] and x["ip"] == ips[dest]]
            all_times.update(count(samples, matched))
            direct = [x for x in matched if start <= x["start"] <= x["end"] <= end]
            check(len(samples) == 3 and len(direct) == row["directCount"], "Different sample population")
            totals.update(count(samples, direct))
        check(sum(totals.values()) == evidence["source"][stage]["attempts"], stage)
        by_stage[stage] = totals
        unrestricted[stage] = all_times
    return dict(run=RUN, scope="positive-overlap-within-original-window",
                stages=by_stage, totals=sum(by_stage.values(), Counter()),
                includingBoundaryCrossings=dict(stages=unrestricted, totals=sum(unrestricted.values(), Counter())))


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        save(Path(sys.argv[2]), analyze(Path(sys.argv[1]), Path(tmp)))
