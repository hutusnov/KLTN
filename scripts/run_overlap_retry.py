"""Confirm a partial S2 result on the overlapping-rule control in a disposable lab."""
from copy import deepcopy
from pathlib import Path
import subprocess
import sys
import time

from scripts.run_synthetic_lab import build_plan, CONFIG, RULE, S2, measure, Trial, check, generate, read, save, steps


def partial(report, labels):
    check(report["exitCode"] == 3 and report["runtimeStatus"] == "complete"
          and report["runtimeExecuted"] and report["summary"]["untested"] == 5
          and len(labels) == 4 and set(labels.values()) == {"match"}, "Expected partial control")


def inputs(split, unreported=False):
    files = dict(generate(split))["overlap"]
    if unreported:
        files["applied"] = deepcopy(files["after"])
        policy, = [obj for obj in files["applied"]["items"] if obj["kind"] == "NetworkPolicy"
                   and obj["metadata"]["name"].endswith("-two")]
        port, = policy["spec"]["ingress"][0]["ports"]
        check(port == {"protocol": "TCP", "port": 8080}, "Unexpected baseline")
        port["port"] = 8081
        files["expectedApplied"] = dict(files["static_labels"])
        files["expectedApplied"].update({"client-beta-80": "under-permission",
                                         "client-beta-81": "over-permission"})
    return files


def check_decision(folder, **expected):
    evidence = read(folder / "selected/evidence.json")
    report = read(folder / "selected/report.json")
    gap = evidence.get("policyScope", {})
    if any(gap.values()):
        check(report.get("policyScopeWarning") == gap, "Missing selected scope warning")
        expected["selectedPolicyScopeWarning"] = gap
    else:
        check("policyScopeWarning" not in report, "Unexpected selected scope warning")
    check(read(folder / "decision.json") == expected, "Unexpected confirmation")


def verify_cli(root, files):
    folder = root / "confirmation"
    check_decision(folder, selectedExitCode=3, confirmed=True, exitCode=int("applied" in files),
          finalReport="full/report.json", sameContext=True)
    inventories = []
    sequence = list(steps(files))
    for name, index, size in (("selected", 3, 4), ("full", 2, 9)):
        labels, count, inv = measure(folder / name, files["tam"], sequence[index]["plan"],
                                     files.get("applied", files["after"])["items"])
        check(count == len(labels) == size, name)
        if name == "selected":
            partial(read(folder / name / "report.json"), labels)
        else:
            check(labels == files.get("expectedApplied", files["static_labels"]), "Unexpected full result")
        inventories.append(inv)
    check(inventories[0] == inventories[1], "Context changed")


def complete_plan(files):
    return build_plan(files["tam"], S2, files["before"]["items"], files["applied"]["items"],
                      files["tam"], selection_rule=RULE)


def verify_pair(root, files):
    verify_cli(root, files)
    folder = root / "reported"
    check_decision(folder, selectedExitCode=1, confirmed=False,
          finalReport="selected/report.json", exitCode=1)
    check(not (folder / "full").exists(),
          "Expected direct rejection without retry")
    labels, n, inv = measure(folder / "selected", files["tam"], complete_plan(files),
                             files["applied"]["items"])
    check(n == len(labels) == 8 and labels == {k: v for k, v in files["expectedApplied"].items()
                                               if k != "other"}, "Unexpected observed labels")
    previous = read(root / "confirmation/selected/evidence.json")
    check(all(previous[key] == value for key, value in inv.items()), "Context changed between commands")


class CliTrial(Trial):
    paired = False

    def invoke(self, args, reported):
        cmd = list(args)
        prefix = "reported" if reported else "cli"
        if reported:
            cmd[cmd.index("--after")+1] = str(self.root / "applied.json")
            cmd[cmd.index("--output")+1] = str(self.root / "reported")
        save(self.root / (prefix + "-command.json"), cmd)
        start = time.monotonic()
        with (self.root / (prefix + ".log")).open("x") as log:
            code = subprocess.call(cmd, stdout=log, stderr=subprocess.STDOUT)
        save(self.root / (prefix + "-time.json"), dict(exit=code, elapsed=time.monotonic()-start))
        check(code == int("applied" in self.files), "Unexpected CLI exit")

    def execute(self, sequence):
        self.preflight()
        for step in sequence[:2]:
            self.transition(step)
            self.probe(step)
        try:
            applied = "applied" in self.files
            self.transition(dict(sequence[2], snapshot="applied") if applied else sequence[2])
            cmd = [sys.executable, "-m", "netpolguard", "probe", *self.flags,
                   "--strategy", S2, "--selection-rule", RULE, "--confirm-partial",
                   "--allowed-namespaces", *self.spaces, "--output", str(self.root / "confirmation"),
                   "--attempts", "1", "--timeout", "1", "--trial-interval", "0.2",
                   "--wait-timeout", "240", "--interval", "2", "--probe-cpu-limit", "1000m"]
            for key in ("before", "after", "tam", "controls", "baseline-tam"):
                cmd.extend(["--" + key, str(self.root / (("tam" if key == "baseline-tam" else key) + ".json"))])
            if self.paired:
                order = self.files["commandOrder"]
                for name in order:
                    self.invoke(cmd, name == "reported")
                verify_pair(self.root, self.files)
            else:
                self.invoke(cmd, False)
                verify_cli(self.root, self.files)
        finally:
            self.transition(sequence[4])
            self.probe(sequence[4])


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
    layout, output, config, *opts = sys.argv[1:]
    check(opts in ([], ["--cli"], ["--unreported"], ["--paired"]), "Unknown option")
    check(layout in ("single", "split"), layout)
    root = Path(output)
    files = inputs(layout == "split", opts in (["--unreported"], ["--paired"]))
    if opts == ["--paired"]:
        files["commandOrder"] = (["reported", "cli"] if layout == "single" else ["cli", "reported"])
    sequence = list(steps(files))
    root.mkdir()
    for name, obj in files.items():
        save(root / (name + ".json"), obj)
    save(root / "order.json", ["open", "baseline", *files.get("commandOrder", ["selected", "reference"]), "restore"])
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    save(root / "run.json", dict(commit=sha, started=time.time(), config=CONFIG))
    trial = CliTrial if opts else OverlapTrial
    instance = trial(root, files, Path(config).resolve(strict=True))
    instance.paired = opts == ["--paired"]
    instance.execute(sequence)
