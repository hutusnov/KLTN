"""Render two isolated checks locally. No branch creation, push or dispatch."""
from pathlib import Path
import sys

import yaml

BRANCH = "feature/kltn-source-price-check"
ROOT = Path(__file__).resolve().parents[1]
GUARD = "github.event.created == true && github.run_attempt == '1' && github.ref == 'refs/heads/" + BRANCH + "'"


def load(name):
    path = ROOT / ".github/workflows" / name
    job = yaml.safe_load(path.read_text(encoding="utf8"))["jobs"]["trial"]
    job["if"] = GUARD
    return job


def build():
    source = load("regression-kind.yml")
    source["steps"] = [s for s in source["steps"] if s.get("if") not in
                       ("inputs.container", "inputs.container && inputs.source_parity")]
    for s in source["steps"]:
        if "SOURCE_PARITY" in s.get("env", {}):
            s["env"]["SOURCE_PARITY"] = "true"
        if s.get("uses", "").startswith("actions/upload-artifact@"):
            s["with"]["name"] = "source-parity-${{ github.run_id }}-${{ github.run_attempt }}"
    price = load("ticket-rule.yml")
    price["strategy"]["matrix"] = {"layout": ["price-wide"]}
    price["strategy"]["max-parallel"] = 1
    if source["timeout-minutes"] != 35 or price["timeout-minutes"] != 25 or "strategy" in source:
        raise ValueError("Unexpected runner budget")
    jobs = {"source": source, "price": price}
    if any(word in str(jobs) for word in ("inputs.", "secrets.", "self-hosted")):
        raise ValueError("Unexpected dependency")
    return {"name": "Isolated source and price checks", "on": {"push": {"branches": [BRANCH]}},
            "permissions": {"contents": "read"}, "jobs": jobs}


if __name__ == "__main__":
    with Path(sys.argv[1]).open("x", encoding="utf8", newline="\n") as output:
        yaml.safe_dump(build(), output, sort_keys=False, width=140)
