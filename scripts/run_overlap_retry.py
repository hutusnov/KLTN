"""Confirm a partial S2 result on the overlapping-rule control in a disposable lab."""
from pathlib import Path
import subprocess
import sys
import time

from scripts.run_synthetic_lab import CONFIG, Trial, check, generate, read, save, steps


def partial(report, labels):
    check(report["exitCode"] == 3 and report["runtimeStatus"] == "complete"
          and report["runtimeExecuted"] and report["summary"]["untested"] == 5
          and len(labels) == 4 and set(labels.values()) == {"match"}, "Expected partial control")


class OverlapTrial(Trial):
    def execute(self, sequence):
        self.preflight()
        for step in sequence[:2]:
            self.transition(step)
            self.probe(step)
        try:
            self.transition(sequence[2])
            start = time.monotonic_ns()
            selected, m, current = self.probe(sequence[3])
            end = time.monotonic_ns()
            partial(read(self.root / "selected/synthetic/report.json"), selected)
            retry = time.monotonic_ns()
            full, n, original = self.probe(sequence[2])
            check(current == original and current and m == 4 and n == 9, "Inventory or attempts")
            check(full == self.files["static_labels"] and set(full.values()) == {"match"}, "Drift")
            finish = time.monotonic_ns()
            save(self.root / "timing.json", dict(start=start, selectedEnd=end, retry=retry, finish=finish))
        finally:
            self.transition(sequence[4])
            self.probe(sequence[4])


if __name__ == "__main__":
    layout, output, config = sys.argv[1:]
    check(layout in ("single", "split"), layout)
    root = Path(output)
    files = dict(generate(layout == "split"))["overlap"]
    sequence = list(steps(files))
    root.mkdir()
    for name, obj in files.items():
        save(root / (name + ".json"), obj)
    save(root / "order.json", ["open", "baseline", "selected", "reference", "restore"])
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    save(root / "run.json", dict(commit=sha, started=time.time(), config=CONFIG))
    OverlapTrial(root, files, Path(config).resolve(strict=True)).execute(sequence)
