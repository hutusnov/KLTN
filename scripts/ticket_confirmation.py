"""Measure automatic S2 confirmation separately from an independent full command."""
from pathlib import Path
import subprocess
import sys
import time

from scripts.run_ticket_slice import CONFIG, TicketTrial, inputs, steps, read, save, check
from scripts.run_synthetic_lab import measure, endpoints
from scripts.run_overlap_retry import check_decision

CASES = ("equivalent-peer", "price-equivalent", "price-wide")


def decision(case):
    check(case in CASES, "Unsupported case")
    if case == "price-wide":
        return dict(selectedExitCode=1, confirmed=False, exitCode=1, finalReport="selected/report.json")
    return dict(selectedExitCode=3, confirmed=True, exitCode=0, finalReport="full/report.json", sameContext=True)


def ordered(first, gate, reference):
    check(first in ("selected", "reference"), "Unexpected first strategy")
    return (gate, reference) if first == "selected" else (reference, gate)


def audit(root, case):
    files = inputs(case)
    seq = list(steps(files))
    for key, value in files.items():
        check(read(root / (key + ".json")) == value, key)
    info = read(root / "run.json")
    check(info["case"] == case and info["config"] == CONFIG, "Run mismatch")
    folder = root / "confirmation"
    expected = decision(case)
    check_decision(folder, **expected)
    check((folder / "full").exists() == expected["confirmed"], "Unexpected retry")
    clock = read(root / "confirmation.time.json")
    check(clock["exit"] == expected["exitCode"] and "--confirm-partial" in clock["cmd"], "Command")
    stages = [("open", 0), ("baseline", 1), ("selected", 3)]
    if expected["confirmed"]:
        stages.append(("full", 2))
    stages.extend([("reference", 2), ("restore", 4)])
    runs, contexts, counts = set(), [], {}
    for stage, idx in stages:
        path = folder / stage if stage in ("selected", "full") else root / stage / "synthetic"
        step = seq[idx]
        labels, n, inv = measure(path, files[step["tam"]], step["plan"], files[step["snapshot"]]["items"])
        ev = read(path / "evidence.json")
        check(ev["runId"] not in runs and inv["controlConfig"] == files["controls"], stage)
        runs.add(ev["runId"])
        check(len(ev["cleanup"]) == ev["safetyBudget"]["probePods"] > 0
              and all(p["deleted"] for p in ev["cleanup"]), "Cleanup")
        if idx in (2, 3):
            contexts.append((inv, endpoints(ev)))
            target = files["static_labels"]
            ids = files["plan"]["selected"] if idx == 3 else target
            check(labels == {k: target[k] for k in ids}, stage)
        else:
            check(set(labels.values()) == {"match"}, stage)
        check(len(labels) == n, "Unexpected attempts")
        counts[stage] = n
    check(all(c == contexts[0] for c in contexts), "Context changed")
    reference = read(root / "reference/synthetic.time.json")
    last = 0
    for t in (read(root / "open/synthetic.time.json"), read(root / "baseline/synthetic.time.json"),
              *ordered(info.get("first", "selected"), clock, reference), read(root / "restore/synthetic.time.json")):
        check(last <= t["start"] < t["end"] and abs(t["end"] - t["start"] - t["elapsed"]) < 0.1, "Timing")
        last = t["end"]
    return dict(run=info, decision=expected, attempts=counts, gateSeconds=clock["elapsed"],
                referenceSeconds=reference["elapsed"], selectedSeconds=read(folder / "selected.time.json")["elapsed"],
                retrySeconds=read(folder / "full.time.json")["elapsed"] if expected["confirmed"] else None)


class ConfirmTrial(TicketTrial):
    def confirm(self, seq):
        cmd = self.probe_command(seq[3], self.root / "confirmation") + ["--confirm-partial"]
        start, tick = time.time(), time.monotonic()
        with (self.root / "confirmation.log").open("x") as log:
            code = subprocess.call(cmd, stdout=log, stderr=subprocess.STDOUT)
        save(self.root / "confirmation.time.json", dict(start=start, end=time.time(),
             elapsed=time.monotonic()-tick, exit=code, cmd=cmd))

    def run_gate(self, seq, first):
        self.preflight()
        for step in seq[:2]:
            self.transition(step)
            labels, _, _ = self.probe(step)
            check(set(labels.values()) == {"match"}, "Baseline")
        try:
            self.transition(seq[2])
            for i, run in enumerate(ordered(first, lambda: self.confirm(seq), lambda: self.probe(seq[2]))):
                if i:
                    self.transition(seq[3])
                run()
        finally:
            self.transition(seq[4])
            self.probe(seq[4])


if __name__ == "__main__":
    case, output, config, *order = sys.argv[1:]
    first, = order or ["selected"]
    ordered(first, None, None)
    decision(case)
    root = Path(output)
    root.mkdir()
    files = inputs(case)
    for key, obj in files.items():
        save(root / (key + ".json"), obj)
    save(root / "run.json", dict(case=case, first=first, config=CONFIG, started=time.time(),
         commit=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()))
    ConfirmTrial(root, files, Path(config).resolve(strict=True)).run_gate(list(steps(files)), first)
    save(root / "verified.json", audit(root, case))
