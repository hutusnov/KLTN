"""Render a branch-only workflow for the two pinned rule proposals."""
import sys
from pathlib import Path
import yaml
from scripts.render_ledger import build as observations, BRANCH as ORIGINAL

BRANCH = "feature/kltn-ledger-rule"


def build():
    workflow = observations()
    workflow["name"] = "Ledger rule verification"
    workflow["on"]["push"]["branches"] = [BRANCH]
    job = workflow["jobs"]["trial"]
    job["if"] = job["if"].replace(ORIGINAL, BRANCH)
    run, cleanup, upload = job["steps"][-3:]
    run["name"] = "Verify candidate, rollback and restore"
    run["run"] = 'python -m scripts.verify_ledger_rule "$SCENARIO" evidence/trial "$KUBECONFIG"'
    upload["with"]["name"] = "rule-" + upload["with"]["name"]
    return workflow


if __name__ == "__main__":
    with Path(sys.argv[1]).open("x", encoding="utf8") as output:
        yaml.safe_dump(build(), output, sort_keys=False, width=120)
