"""Separate observed VM probe costs from the modeled cost of one strategy per trial."""

import csv
import json
from pathlib import Path
import sys
import tarfile

from scripts.replay_vm_series import CASES, series
from scripts.run_ticket_slice import check

CONTROLS = {
    "before": ["listener", "network-allow", "network-deny"],
    "after": ["listener", "network-allow"],
}


def count_controls(samples):
    total = 0
    for sample in samples:
        for phase, expected in CONTROLS.items():
            checks = sample["controlEvidence"][phase]
            check(
                [v["kind"] for v in checks] == expected and all(v["healthy"] is True for v in checks),
                "Missing or unhealthy control",
            )
            total += len(checks)
    return total


def costs(stages):
    full = stages["reference"]
    selected = stages["selected"]
    common = sum(stages[k]["seconds"] for k in ("open", "baseline", "restore"))
    return dict(
        fullSeconds=full["seconds"],
        s2Seconds=selected["seconds"],
        commonSeconds=common,
        commandReductionPct=100 * (1 - selected["seconds"] / full["seconds"]),
        modeledReductionPct=100 * (full["seconds"] - selected["seconds"]) / (common + full["seconds"]),
    )


def rows(root):
    measured = series(root)
    expected = Path(__file__).resolve().parents[1] / "docs/experiments/vm-series.json"
    check(measured == json.loads(expected.read_text(encoding="utf8")), "Different source archives")
    for row, (folder, case) in zip(measured["trials"], CASES.values(), strict=True):
        values = dict(case=case)
        with tarfile.open(root / row["archive"]) as tar:
            for stage, metrics in row["stages"].items():
                with tar.extractfile(f"{folder}/{stage}/synthetic/evidence.json") as stream:
                    ev = json.load(stream)
                check(len(ev["samples"]) == metrics["probes"], "Attempt mismatch")
                values[stage + "Primary"] = metrics["probes"]
                values[stage + "Controls"] = count_controls(ev["samples"])
                values[stage + "WindowSeconds"] = ev["stageSeconds"]["probeWindow"]
                values[stage + "CleanupSeconds"] = ev["stageSeconds"]["cleanup"]
        yield dict(**values, **costs(row["stages"]))


if __name__ == "__main__":
    table = list(rows(Path(sys.argv[1])))
    with Path(sys.argv[2]).open("x", newline="", encoding="utf8") as out:
        writer = csv.DictWriter(out, fieldnames=table[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(table)
