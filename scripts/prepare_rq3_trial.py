"""Reconstruct frozen sandbox inputs without a candidate patch or cluster access."""
import argparse
from pathlib import Path

from scripts.rq3_sandbox import DOCS, prepare, prepare_trial, read


if __name__ == "__main__":
    cases = {row["folder"]: row for row in read(DOCS / "rq3-sandbox.json")["cases"]}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("cases", nargs="+", choices=cases)
    args = parser.parse_args()
    if len(set(args.cases)) != len(args.cases):
        parser.error("Duplicate sandbox case")
    plan = prepare("small")
    args.directory.mkdir()
    for name in args.cases:
        prepare_trial(plan, cases[name], args.directory)
