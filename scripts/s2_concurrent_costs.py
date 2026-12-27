"""Replay simultaneous application control windows, preserving S2 stage definitions."""
import csv
from datetime import datetime
from pathlib import Path
import sys

from scripts.rq3_window import union_seconds
from scripts.scale_stage_costs import split_sample
from scripts.s2_medium_stages import export
from scripts.s2_target_costs import check, read, ROOT


def windows(data):
    controls, primary, epochs = [], [], []
    check(data["status"] == "complete" and data["samples"], "Missing observations")
    for sample in data["samples"]:
        split_sample(sample)
        group = sample["controlEvidence"]
        primary.append((group["sampleStartedMonotonic"], group["sampleFinishedMonotonic"]))
        for phase in ("before", "after"):
            events = group[phase]
            controls.append((min(e["startedMonotonic"] for e in events),
                             max(e["finishedMonotonic"] for e in events)))
            for e in events:
                for key in ("started", "finished"):
                    stamp = datetime.fromisoformat(e[key + "At"])
                    check(stamp.tzinfo is not None, "Missing UTC offset")
                    epochs.append(stamp.timestamp() - e[key + "Monotonic"])
    check(abs(sum(b-a for a, b in controls + primary) - union_seconds(controls + primary)) < .001,
          "Overlapping samples within one application")
    return controls, primary, epochs


def concurrent(left, right, wall):
    a, x, times = left
    b, y, other = right
    epochs = times + other
    check(max(epochs) - min(epochs) < .1, "Incompatible time bases")
    controls, primary = union_seconds(a+b), union_seconds(x+y)
    total = union_seconds(a+b+x+y)
    check(max(v for _, v in a+b+x+y) - min(u for u, _ in a+b+x+y) <= wall + .001,
          "Outside branch")
    return dict(target=union_seconds(a), other=union_seconds(b),
                simultaneous=max(0, union_seconds(a)+union_seconds(b)-controls),
                anyControl=controls, controlDuringPrimary=max(0, controls+primary-total),
                controlWithoutPrimary=total-primary, branch=wall)


def replay(roots):
    with (ROOT / "s2-medium-stages.csv").open(encoding="utf8") as stream:
        published = list(csv.DictReader(stream))
    for row, original in zip(export(roots), published, strict=True):
        check({k: str(v) for k, v in row.items()} == original, "Stage summary changed")
        folder = roots[row["block"]-1] / ("case%02d" % row["index"]) / "full-matrix"
        app = row["case"].split("/")[0]
        other, = {"teastore", "online-boutique"} - {app}
        a, b = [windows(read(folder / k / "evidence.json")) for k in (app, other)]
        check(len(a[1])+len(b[1]) == 473 and len(a[1]) == row["full_targetSamples"], "Sample count")
        data = concurrent(a, b, row["full_branchSeconds"])
        check(abs(data["target"]-row["full_controlsSeconds"]) < .001, "Target mismatch")
        yield dict(block=row["block"], case=row["case"], **{k: round(v, 4) for k,v in data.items()},
                   s2Control=round(row["s2_controlsSeconds"], 4), s2Branch=round(row["s2_branchSeconds"], 4))


if __name__ == "__main__":
    *roots, out = map(Path, sys.argv[1:])
    check(len(roots) == 4, "Expected four medium blocks and an output path")
    rows = list(replay(roots))
    with out.open("x", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
