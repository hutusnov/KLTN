"""Package an offline replay from two local evidence directories. No raw data in Git."""
import argparse
import shutil
from pathlib import Path

from scripts.demo_thesis import ROOT, CASES, measured


def copy(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)


def package(reference, model, out):
    out.mkdir()
    for name, src, method in (("rule", reference, "rule-based"), ("model", model, "model-import")):
        for case in CASES:
            folder = case + "-verified"
            measured(src / folder, case, method)
            for f in ("tam.json", "proposal.json", "before/oam.json", "after/oam.json"):
                copy(src / folder / f, out / "data" / name / folder / f)
    for f in ("scripts/demo_thesis.py", "scripts/rq2_synthetic.py", "scripts/score_single_node.py",
              "docs/experiments/ec2-180/pairs.csv", "docs/experiments/rq3-history.json",
              "docs/demo-thesis.md", "scripts/Demo.cmd"):
        copy(ROOT / f, out / ("Demo.cmd" if f.endswith(".cmd") else f))
    for module in ("tam", "oam", "diff", "change_analyzer", "probe_planner", "mutations", "remediation"):
        for f in (ROOT / "src/netpolguard" / module).glob("*"):
            if f.name != "__main__.py" and f.suffix in (".py", ".json"):
                copy(f, out / f.relative_to(ROOT))
    for name in ("__init__.py", "documents.py"):
        copy(ROOT / "src/netpolguard" / name, out / "src/netpolguard" / name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("reference", "model", "output"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    package(args.reference, args.model, args.output)
