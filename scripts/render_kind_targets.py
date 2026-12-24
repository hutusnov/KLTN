"""Render a branch-only, one-shot workflow locally. This command never dispatches it."""
from pathlib import Path
import sys
import yaml

from scripts.extended_kind_schedule import load, schedule

BRANCH = "feature/rq2-kind-targets-14"


def build():
    rows = schedule(load("rq2-pilot.csv"), load("s2-extended-evidence.csv"))
    if rows != load("extended-kind-schedule.csv"):
        raise ValueError("Schedule changed")
    cases = [r for r in rows if r["phase"] == "new-target"]
    if len(cases) != 14 or len({k for r in cases for k in r["planned"].split()}) != 37:
        raise ValueError("Incorrect first wave")
    matrix = [dict(slot=f"target-{i:02}", key=r["case"], planned=r["planned"])
              for i, r in enumerate(cases, 1)]
    path = Path(__file__).resolve().parents[1] / ".github/workflows/scope-retry.yml"
    base = yaml.load(path.read_bytes(), Loader=yaml.BaseLoader)["jobs"]["trial"]["steps"]
    named = {s.get("name"): s for s in base}

    def action(prefix):
        step, = [s for s in base if s.get("uses", "").startswith("actions/" + prefix + "@")]
        return step

    checkout, = [s for s in base if "name" not in s and "checkout@" in s.get("uses", "")]
    validate = named["Validate extended case before cluster creation"]
    del validate["if"]
    validate["run"] = validate["run"].replace('save(Path("evidence/extended-case.json")',
        '''if sorted(key.split("/")[0] + "/" + rid for rid in files["plan"]["selected"]) != os.environ["PLANNED"].split():
    raise ValueError("Unexpected relation selection")
save(Path("evidence/extended-case.json")''')
    run = dict(name="Measure and replay", env={"PYTHONPATH": "src:."}, **{"timeout-minutes": 45},
               run="""set -euo pipefail
kubectl version -o json > evidence/kubernetes.json
kubectl -n kube-system get ds cilium -o jsonpath='{.spec.template.spec.containers[*].image}' > evidence/cilium.txt
python -m scripts.tea_recommender_trial evidence/trial "$KUBECONFIG" --case "$EXTENDED_CASE"
python -m scripts.tea_recommender_trial evidence/trial --case "$EXTENDED_CASE"
""")
    upload = action("upload-artifact")
    upload["with"]["name"] = "rq2-${{ matrix.slot }}-${{ github.run_id }}-${{ github.run_attempt }}"
    steps = [checkout, action("setup-python"), named["Prepare tools"], validate,
             named["Create disposable cluster"], run, named["Record status and remove cluster"], upload]
    job = {"if": "github.event.created && github.run_attempt == '1'",
           "runs-on": "ubuntu-24.04", "timeout-minutes": 65,
           "strategy": {"fail-fast": False, "max-parallel": 2, "matrix": {"include": matrix}},
           "env": {"EXTENDED_CASE": "${{ matrix.key }}", "PLANNED": "${{ matrix.planned }}"}, "steps": steps}
    return {"name": "RQ2 isolated target trials", "on": {"push": {"branches": [BRANCH]}},
            "permissions": {"contents": "read"}, "jobs": {"trial": job}}


if __name__ == "__main__":
    data = build()
    with Path(sys.argv[1]).open("x", encoding="utf8") as stream:
        yaml.safe_dump(data, stream, sort_keys=False, width=120)
