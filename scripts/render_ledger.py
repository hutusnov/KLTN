"""Generate an observation-only workflow for a single disposable branch."""
import sys
from pathlib import Path
import yaml

from scripts.run_ledger import CASES, ROOT

BRANCH = "feature/kltn-ledger-observation"


def build():
    template = ROOT / ".github/workflows/synthetic-kind.yml"
    job = yaml.load(template.read_bytes(), Loader=yaml.BaseLoader)["jobs"]["trial"]
    job["strategy"] = {"fail-fast": False, "matrix": {"scenario": list(CASES)}}
    job["timeout-minutes"] = 25
    job["if"] = f"github.event.created == true && github.run_attempt == '1' && github.ref == 'refs/heads/{BRANCH}'"
    run, cleanup, upload = job["steps"][-3:]
    if "scripts.run_synthetic_lab" not in run["run"] or "kind delete cluster" not in cleanup["run"]:
        raise ValueError("Unexpected template")
    run["env"].pop("LAYOUT")
    run["name"] = "Observe open access, baseline, fault and restoration"
    run["timeout-minutes"] = 19
    run["run"] = 'python -m scripts.run_ledger "$SCENARIO" evidence/trial --execute-kind "$KUBECONFIG"'
    upload["with"]["name"] = "ledger-${{ matrix.scenario }}-${{ github.run_id }}-${{ github.run_attempt }}"
    return {"name": "Ledger observations", "on": {"push": {"branches": [BRANCH]}},
            "permissions": {"contents": "read"}, "jobs": {"trial": job}}


if __name__ == "__main__":
    with Path(sys.argv[1]).open("x", encoding="utf8") as out:
        yaml.safe_dump(build(), out, sort_keys=False, width=120)
