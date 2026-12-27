"""Collect full-matrix observations only, on an explicitly selected disposable kind lab."""
import argparse
from pathlib import Path
import subprocess
import time

from scripts.ledger_holdout import freeze, generate
from scripts.run_synthetic_lab import Trial, CONFIG, steps, check, read, save

ROOT = Path(__file__).resolve().parents[1]
CASES = ("port-union", "peer-intersection")


def prepare(case, root):
    check(freeze() == read(ROOT / "research-design/ledger-holdout.json"), "Frozen inputs changed")
    files = dict(generate())[case]
    sequence = [s for s in steps(files) if s["stage"] != "selected"]
    root.mkdir()
    for key, obj in files.items():
        save(root / (key + ".json"), obj)
    save(root / "sequence.json", sequence)
    return files, sequence


def execute(trial, sequence):
    trial.preflight()
    records = {}
    identities = []

    def observe(step):
        trial.transition(step)
        labels, count, inv = trial.probe(step)
        records[step["stage"]] = dict(labels=labels, attempts=count)
        identities.append([inv[k] for k in ("originalInventory", "controlInventory", "controlConfig",
                                           "endpointIdentities")] + [inv["policySnapshot"]["namespaceLabels"]])

    observe(sequence[0])
    observe(sequence[1])
    try:
        observe(sequence[2])
    finally:
        observe(sequence[3])
    stable = all(x == identities[0] for x in identities)
    matches = records["reference"]["labels"] == trial.files["static_labels"]
    save(trial.root / "observations.json", dict(stages=records, stableInventory=stable, agreesWithStatic=matches))
    check(stable and matches, "Inspect inventory or observed drift before remediation")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=CASES)
    parser.add_argument("output", type=Path)
    parser.add_argument("--execute-kind", type=Path)
    args = parser.parse_args()
    files, sequence = prepare(args.case, args.output)
    if args.execute_kind:
        sha = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        save(args.output / "run.json", dict(commit=sha, started=time.time(), config=CONFIG, case=args.case))
        execute(Trial(args.output, files, args.execute_kind.resolve(strict=True)), sequence)
