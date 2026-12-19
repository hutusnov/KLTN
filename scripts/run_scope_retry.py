"""Measure an explicit, lab-only full-matrix retry after a live scope warning."""
from pathlib import Path
import subprocess
import sys
import time

from scripts.audit_s2_pair import RULE, S2, replay_guard
from scripts.run_label_trial import LabelTrial, CONFIG, inputs, read, save, steps, check


def warning(files, root):
    evidence = read(root / "guard/evidence.json")
    report = read(root / "guard/report.json")
    check(not evidence.get("samples") and report["orchestration"]["exitCode"] == 3
          and not report["runtimeExecuted"] and report["summary"]["untested"] == 9, "Unexpected probe")
    mode, missing = replay_guard(files["tam"], files["before"]["items"],
                                 files["after"]["items"], set(), evidence)
    check(mode == "emptyScopeChecked" and missing and not evidence["liveScope"]["fallbackReason"],
          "No confirmed scope expansion")
    return missing, evidence["emptyScopeInventory"]


class RetryTrial(LabelTrial):
    def execute(self, sequence):
        self.preflight()
        for step in sequence[:2]:
            self.transition(step)
            self.probe(step)
        try:
            self.transition(sequence[2])
            cmd = [sys.executable, "-m", "netpolguard", "probe", *self.flags,
                   "--tam", str(self.root / "tam.json"), "--controls", str(self.root / "controls.json"),
                   "--strategy", S2, "--selection-rule", RULE, "--check-empty-scope",
                   "--allowed-namespaces", *self.spaces, "--output", str(self.root / "guard")]
            for key in ("before", "after", "baseline-tam"):
                cmd.extend(["--" + key, str(self.root / (("tam" if key == "baseline-tam" else key) + ".json"))])
            save(self.root / "guard-command.json", cmd)
            with (self.root / "guard.log").open("x") as log:
                start = time.monotonic_ns()
                rc = subprocess.call(cmd, stdout=log, stderr=subprocess.STDOUT)
                end = time.monotonic_ns()
            check(rc == 3, "Expected inconclusive exit")
            missing, pods = warning(self.files, self.root)
            retry = time.monotonic_ns()
            labels, count, inventory = self.probe(sequence[2])
            finish = time.monotonic_ns()
            save(self.root / "timing.json", dict(start=start, guardEnd=end, retry=retry, finish=finish))
            check(pods == inventory["originalInventory"], "Pods changed before retry")
            check(count == 9 and labels == self.files["static_labels"], "Unexpected full result")
            check(all(k in missing for k, v in labels.items() if v != "match"), "Warning missed endpoint")
        finally:
            self.transition(sequence[4])
            self.probe(sequence[4])


if __name__ == "__main__":
    layout, output, config = sys.argv[1:]
    check(layout in ("single", "split"), layout)
    root = Path(output)
    files = inputs(layout == "split")
    sequence = list(steps(files))
    root.mkdir()
    for name, obj in files.items():
        save(root / (name + ".json"), obj)
    save(root / "order.json", ["open", "baseline", "guard", "reference", "restore"])
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    save(root / "run.json", dict(commit=sha, started=time.time(), fullConfig=CONFIG))
    RetryTrial(root, files, Path(config).resolve(strict=True)).execute(sequence)
