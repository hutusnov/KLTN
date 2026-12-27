"""Render a single-use paired Train Ticket scale workflow without dispatching."""
from pathlib import Path
import sys
import yaml

BRANCH = "feature/kltn-ticket-balanced"
ROOT = Path(__file__).resolve().parents[1]


def build():
    template = ROOT / ".github/workflows/ticket-slice.yml"
    job = yaml.load(template.read_bytes(), Loader=yaml.BaseLoader)["jobs"]["trial"]
    rows = [dict(layout=f"scale-{size}", first=first, limit=limit, measure=limit-5)
            for size, limit in ((10, 30), (25, 55), (50, 95))
            for first in ("reference", "selected")]
    job["strategy"] = {"max-parallel": 2, "fail-fast": False, "matrix": {"include": rows}}
    job["timeout-minutes"] = "${{ matrix.limit }}"
    job["if"] = f"github.event.created == true && github.run_attempt == '1' && github.ref == 'refs/heads/{BRANCH}'"
    job["name"] = "${{ matrix.layout }} / ${{ matrix.first }}"
    measurement, cleanup, upload = job["steps"][-3:]
    if "scripts.run_ticket_slice" not in measurement["run"] or "kind delete cluster" not in cleanup["run"]:
        raise ValueError("Changed workflow template")
    measurement["env"].pop("CONFIRM")
    measurement["env"]["FIRST"] = "${{ matrix.first }}"
    measurement["timeout-minutes"] = "${{ matrix.measure }}"
    measurement["run"] = """set -euo pipefail
git rev-parse HEAD > evidence/commit.txt
printf '%s %s\\n' "$CASE" "$FIRST" > evidence/order.txt
python -m scripts.run_ticket_slice "$CASE" evidence/trial "$KUBECONFIG" "$FIRST"
"""
    upload["with"]["name"] = "ticket-${{ matrix.layout }}-${{ matrix.first }}-${{ github.run_id }}-${{ github.run_attempt }}"
    return {"name": "Train Ticket balanced scale checks", "on": {"push": {"branches": [BRANCH]}},
            "permissions": {"contents": "read"}, "jobs": {"trial": job}}


if __name__ == "__main__":
    with Path(sys.argv[1]).open("x", encoding="utf8") as output:
        yaml.safe_dump(build(), output, sort_keys=False, width=120)
