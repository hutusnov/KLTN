"""Reconcile saved GitHub Actions job steps with commit status transitions."""
import argparse
from collections import Counter
from datetime import datetime
import json
from pathlib import Path

from scripts.score_single_node import check, read


def transition(run, job, statuses):
    check(len(statuses) == 2 and len({s["id"] for s in statuses}) == 2, "Status pair")
    start, end = sorted(statuses, key=lambda s: s["created_at"])
    url = f"https://github.com/hutusnov/KLTN/actions/runs/{run['id']}"
    check(all(s["target_url"] == url and s["context"] == "NetPolGuard / AWS PR gate"
              for s in statuses), "Wrong run or context")
    check(start["state"] == "pending" and end["state"] in ("failure", "success"), "Invalid transition")
    at = lambda t: datetime.fromisoformat(t.replace("Z", "+00:00"))
    a, b = at(start["created_at"]), at(end["created_at"])
    check(at(job["started_at"]) <= a <= b <= at(job["completed_at"]), "Outside job")
    return dict(pendingId=start["id"], finalId=end["id"], pendingAt=start["created_at"],
                finalAt=end["created_at"], state=end["state"], seconds=int((b-a).total_seconds()))


def audit(root):
    rows = []
    runs = read(root / "runs.json")
    check(len({r["id"] for r in runs}) == len(runs), "Duplicate run")
    for run in runs:
        job = read(root / f"{run['id']}.json")
        check(job["name"] == "runtime" and job["conclusion"] == run["conclusion"], "Job mismatch")
        steps = {s["name"]: s["conclusion"] for s in job["steps"]}
        row = dict(run=run["id"], commit=run["head_sha"], event=run["event"], attempt=run["run_attempt"],
                   conclusion=run["conclusion"], job=job["id"],
                   labStep=steps.get("Create lab and run regression cases"),
                   failedSteps=[k for k, v in steps.items() if v == "failure"])
        if steps.get("Save PR status receipt") == "success":
            row["gate"] = transition(run, job, read(root / f"status-{run['id']}.json"))
        rows.append(row)
    return dict(workflow=Counter(r["conclusion"] for r in rows),
                gate=Counter(r["gate"]["state"] for r in rows if "gate" in r), runs=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    report = audit(args.root)
    with args.output.open("x", encoding="utf8") as f:
        json.dump(report, f, indent=2)
        f.write("\n")
