"""Read archived CI outputs without credentials, GitHub requests or cluster operations."""
import argparse
import hashlib
import json
import tarfile
from datetime import datetime
from pathlib import Path

from netpolguard.diff import compare
from netpolguard.runtime.audit import replay
from netpolguard.documents import load_document
from scripts.pr_gate import replay_case, replay_suite
from scripts.render_ci_summary import build
from scripts.run_s2_lab import EXPECTED
from scripts.score_single_node import check, read


def phase_times(verification, nodes):
    """Only the two archived three-case workflows, using recorded wall timestamps."""
    node, = nodes["items"]
    ready, = [c for c in node["status"]["conditions"] if c["type"] == "Ready"]
    created = datetime.fromisoformat(node["metadata"]["creationTimestamp"])
    available = datetime.fromisoformat(ready["lastTransitionTime"])
    previous = datetime.fromisoformat(verification["startedAt"])
    check(ready["status"] == "True" and created <= available <= previous, "Invalid node timeline")
    steps = verification["steps"]
    expected = ["preflight", "apply-app.yaml", "apply-controls-app.yaml", "readiness",
                "apply-baseline", "probe-baseline", "apply-blocked", "probe-blocked",
                "apply-open", "probe-open", "restore-baseline", "pods-after"]
    check([s["step"] for s in steps] == expected, "Unexpected historical steps")
    spans = {}
    for step in steps:
        name = step["step"]
        start, end = (datetime.fromisoformat(step[k]) for k in ("startedAt", "finishedAt"))
        check(previous <= start <= end and step["exitCode"] == int(name in ("probe-blocked", "probe-open")),
              name)
        spans[name] = (start, end)
        previous = end
    check(previous <= datetime.fromisoformat(verification["timeUTC"]), "Step ends after verification")
    return dict(clusterCreationSeconds=None, nodeRegistrationToReadySeconds=(available-created).total_seconds(),
                deploymentToReadySeconds=(spans["readiness"][1]-spans["apply-app.yaml"][0]).total_seconds(),
                probeCommandSeconds={k[6:]: (b-a).total_seconds() for k, (a, b) in spans.items()
                                     if k.startswith("probe-")})


def audit(root, run_id, pr):
    meta = read(root / "github-run.json")
    check(str(meta["id"]) == run_id and meta["conclusion"] == "success" and
          meta["event"] == "workflow_dispatch", root)
    suffix = run_id + "-" + str(meta["run_attempt"])
    lab = root / ("aws-lab-" + suffix)
    cleanup = read(root / ("aws-cleanup-" + suffix) / "cleanup.json")
    check(cleanup["exported"] and cleanup["artifactId"] and cleanup["instances"] and
          all(i["state"] == "terminated" for i in cleanup["instances"]), "Missing cleanup")
    report = build(lab, "historical-replay")
    check(report["suiteAccepted"] and report["source"]["run"] == run_id, root)
    for name, key in (("source", "source"), ("evidence", "export")):
        check(hashlib.sha256((lab / (name + ".tar.gz")).read_bytes()).hexdigest()
              == report[key]["sha256"], key)
    with tarfile.open(lab / "evidence.tar.gz") as archive:
        def load(location):
            matches = [m for m in archive.getmembers() if m.isfile() and
                       m.name.removeprefix("./").removeprefix("evidence/") == location]
            check(len(matches) == 1, location)
            value = json.load(archive.extractfile(matches[0]))
            check(value == read(lab / "evidence" / location), location)
            return value
        times = phase_times(load("runtime/verification.json"), load("bootstrap/nodes.json"))
        cases = {}
        fixture = load_document(Path(__file__).resolve().parents[1] / "examples/runtime/tam.yaml")
        for name, expected in EXPECTED.items():
            path = "runtime/" + name + "/"
            raw = load(path + "evidence.json")
            saved = load(path + "report.json")
            oam = load(path + "oam.json")
            actual = compare(load(path + "tam.json"), oam)
            check(oam["strategy"] == "full-matrix" and all(saved[k] == actual[k]
                  for k in ("relations", "summary", "exitCode")), name)
            check({r["relationId"]: r["classification"] for r in actual["relations"]} == expected, name)
            check(replay_case(lab / "evidence" / path, fixture), "PR evidence replay: " + name)
            rebuilt = replay(fixture, lab / "evidence" / path)
            check(rebuilt["runId"] == actual["runId"] and rebuilt["summary"] == actual["summary"], name)
            cases[name] = dict(rawReplay=True, sampleCount=len(raw["samples"]), observationId=rebuilt["runId"],
                               controllerReplay=True, exitCode=actual["exitCode"], attempts=len(oam["attempts"]),
                               classifications=expected)
    elapsed = datetime.fromisoformat(meta["updated_at"]) - datetime.fromisoformat(meta["run_started_at"])
    result = dict(fourCaseReplay=replay_suite(lab), runId=run_id, trigger=meta["event"], commit=report["source"]["commit"],
                  started=meta["run_started_at"], lastUpdateSeconds=elapsed.total_seconds(),
                  phases=times, suiteSeconds=report["durationSeconds"], archiveSha256=report["export"]["sha256"],
                  restoredBaselineProbed=report["restoredBaselineProbed"], cases=cases)
    if pr:
        receipt = read(root / ("pr-status-" + suffix) / "pr-status.json")
        source = read(lab / "pr-source.json")
        check(receipt["state"] == "success" and receipt["headSha"] == source["headSha"] ==
              result["commit"] and source["controllerCommit"] == meta["head_sha"], "PR binding")
        result.update(prNumber=source["number"], historicalStatus=receipt["state"])
        rejected = read(root / "rejected-sha-jobs.json")["jobs"][0]
        steps = {s["name"]: s["conclusion"] for s in rejected["steps"]}
        check(steps["Validate and freeze PR source"] == "failure" and
              steps["Create lab and run regression cases"] == "skipped", "Rejected job")
        result["rejectedSourceRun"] = rejected["run_id"]
    return result


def generate(base):
    report = {"scope": "historical-evidence-only", "newWorkflowExecuted": False, "runs": [
        audit(base / "aws-ci-20261112-43217015148", "43217015148", False),
        audit(base / "pr-ci-20261114-43598058782", "43598058782", True)]}
    ids = [case["observationId"] for run in report["runs"] for case in run["cases"].values()]
    check(len(ids) == len(set(ids)) == 6, "Expected six distinct historical observations")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    data = generate(args.base)
    with args.output.open("x", encoding="utf8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
