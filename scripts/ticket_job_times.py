"""Reconstruct paired job timing from archived Train Ticket measurements, in seconds."""
from datetime import datetime
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile

DOCS = Path(__file__).resolve().parents[1] / "docs/experiments"


def require(ok, what):
    if not ok:
        raise ValueError(what)


def timestamp(text):
    stamp = datetime.fromisoformat(text)
    require(stamp.tzinfo is not None, "Missing time zone")
    return stamp.timestamp()


def interval(obj):
    start, end = timestamp(obj["started_at"]), timestamp(obj["completed_at"])
    require(obj["conclusion"] == "success" and start < end, "Incomplete interval")
    return start, end


def timeline(z, job, trial):
    start, end = interval(job)
    step, = [s for s in job["steps"] if s["name"] == "Create disposable cluster"]
    create, ready = interval(step)
    commands = [json.loads(line) for line in z.read("trial/commands.jsonl").splitlines()]
    deploy = next(c["time"] for c in commands if (c["body"] or {}).get("kind") == "Namespace")
    require(start <= create < ready <= deploy, "Deployment order")
    previous = deploy
    first = trial["first"]
    second = {"reference": "selected", "selected": "reference"}[first]
    result = dict(job=end-start, cluster=ready-create)
    for stage in ("open", "baseline", first, second, "restore"):
        path = "trial/" + stage + "/synthetic"
        timing = json.loads(z.read(path + ".time.json"))
        evidence = json.loads(z.read(path + "/evidence.json"))
        phases = evidence["stageSeconds"]
        window = phases["probeWindow"]
        elapsed = timing["elapsed"]
        require(previous <= timing["start"] < timing["end"] <= end + 1, "Trial chronology")
        require(evidence["status"] == "complete" and 0 < window <= elapsed and
                elapsed == trial["stages"][stage]["seconds"], "Stage mismatch")
        previous = timing["end"]
        if stage == "open":
            init = timestamp(evidence["runStartedAt"])
            require(timing["start"] <= init and 0 < phases["workloadReadiness"] and
                    init + phases["workloadReadiness"] <= timing["end"], "Readiness interval")
            result.update(deployToReady=init-deploy+phases["workloadReadiness"],
                          readinessPhase=phases["workloadReadiness"])
        elif stage in ("reference", "selected"):
            result[stage+"Window"] = window
            result[stage+"Command"] = elapsed
    return {k: round(v, 3) for k, v in result.items()}


def compute(archive):
    pinned = json.loads((DOCS/"ticket-balanced.json").read_bytes())
    commit, = pinned
    manifest = json.loads((DOCS/"ticket-balanced-manifest.json").read_bytes())
    rows = {}
    with ZipFile(archive) as bundle:
        jobs = json.loads(bundle.read("jobs.json"))
        require(len(jobs) == len(manifest) == 6 and json.loads(bundle.read("manifest.json")) == manifest,
                "Wrong batch")
        for entry in manifest:
            key = entry["case"] + " / " + entry["first"]
            job, = [j for j in jobs if j["name"] == key]
            trial, = [t for t in pinned[commit]["trials"] if t["archive"] == entry["archive"]]
            data = bundle.read(entry["archive"])
            require(sha256(data).hexdigest() == entry["sha256"] and job["head_sha"] == commit, "Source mismatch")
            with ZipFile(BytesIO(data)) as z:
                rows[key] = timeline(z, job, trial)
    require(len(rows) == 6, "Incomplete pairs")
    return dict(run=51576627843, unit="seconds", pairs=rows)


if __name__ == "__main__":
    output = compute(sys.argv[1])
    with Path(sys.argv[2]).open("x", encoding="utf8") as handle:
        print(json.dumps(output, indent=2), file=handle)
