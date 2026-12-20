"""Split GitHub job timing and runner intervals for the six confirmation pairs."""
from datetime import datetime
import json
from pathlib import Path
from statistics import median
import sys
import zipfile

from scripts.replay_ticket_confirmation import check, read, save, paired

DOCS = Path(__file__).resolve().parents[1] / "docs/experiments"


def stamp(text):
    t = datetime.fromisoformat(text)
    check(t.tzinfo is not None, "Missing timezone")
    return t.timestamp()


def job_times(job):
    start, end = stamp(job["started_at"]), stamp(job["completed_at"])
    bounds = []
    for name in ("Create disposable cluster", "Check Train Ticket service connectivity and probe isolation",
                 "Record status and remove cluster"):
        step, = [s for s in job["steps"] if s["name"] == name]
        check(step["conclusion"] == (job["conclusion"] if len(bounds) == 2 else "success"), name)
        bounds.extend((stamp(step["started_at"]), stamp(step["completed_at"])))
    check([start, *bounds, end] == sorted([start, *bounds, end]), "Invalid step order")
    return dict(job=end-start, cluster=bounds[1]-bounds[0], experiment=bounds[3]-bounds[2],
                teardown=bounds[5]-bounds[4])


def intervals(z, record):
    def load(path):
        return json.loads(z.read("trial/" + path))
    events = [json.loads(line) for line in z.read("trial/commands.jsonl").splitlines()]
    create, = [e["time"] for e in events if e["command"][5] == "create" and
               (e["body"] or {}).get("kind") == "Namespace"]
    opened = load("open/synthetic.time.json")
    ev = load("open/synthetic/evidence.json")
    ready = [r for r in ev["waits"] if r["stage"] == "workload-readiness"][-1]
    wait = ev["stageSeconds"]["workloadReadiness"]
    check(ready["ready"] and abs(wait-ready["elapsedSeconds"]) < 1, "Readiness timing")
    check(create < opened["start"] < opened["end"]-wait, "Deployment interval")
    def window(path):
        return load(path + "/evidence.json")["stageSeconds"]["probeWindow"]
    control = record["decision"]["confirmed"]
    gate = window("confirmation/selected") + (window("confirmation/full") if control else 0)
    ref = window("reference/synthetic")
    check(0 < gate < record["gateSeconds"] and 0 < ref < record["referenceSeconds"], "Probe timing")
    return dict(submission=opened["start"]-create, readiness=wait, gateProbe=gate, referenceProbe=ref,
                gateCommand=record["gateSeconds"], referenceCommand=record["referenceSeconds"])


def summarize(folder, jobs):
    data = paired(folder)
    check(data == read(DOCS / "ticket-confirmation-orders.json"), "Historical result mismatch")
    check(len(jobs) == len({j["id"] for j in jobs}) == 7, "Job count")
    rows, failed = {}, {}
    for job in jobs:
        run, attempt = job["run_id"], job["run_attempt"]
        group = data["selectedFirst" if run == 50651637186 else "referenceFirst"]
        case, = [k for k in group["cases"] if job["name"] == f"trial ({k})"]
        record = group["cases"][case]
        check(group["run"] == run and record["run"]["commit"] == job["head_sha"], "Revision mismatch")
        key = f"ticket-{case}-{run}-{attempt}"
        times = job_times(job)
        if job["conclusion"] != "success":
            check(key == "ticket-price-equivalent-50652978078-1" and job["conclusion"] == "failure", key)
            failed[key] = times
            continue
        check(attempt == (2 if case == "price-equivalent" and run == 50652978078 else 1), key)
        with zipfile.ZipFile(folder / (key + ".zip")) as z:
            times.update(intervals(z, record))
        check(sum(times[k] for k in ("submission", "readiness", "gateCommand", "referenceCommand"))
              < times["experiment"], "Components exceed experiment")
        rows[key] = times
    check(len(rows) == 6 and len(failed) == 1, "Incomplete set")
    return dict(seconds=rows, failedBeforeMeasurement=failed,
                medianSeconds={k: median(r[k] for r in rows.values()) for k in next(iter(rows.values()))})


if __name__ == "__main__":
    save(Path(sys.argv[2]), summarize(Path(sys.argv[1]), read(DOCS / "ticket-ci-jobs.json")))
