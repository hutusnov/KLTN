"""Create a portable, offline view of verified Kubernetes trial archives."""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from scripts.audit_rq3_trial import audit
from scripts.replay_synthetic_study import collect, read, check

DOCS = Path(__file__).resolve().parents[1] / "docs/experiments"


def compact(report):
    return {r["relationId"]: [r["source"], r["destination"], r["port"], r["expected"],
                              r["classification"], len(r["probes"])] for r in report["relations"]}


def build(directory):
    manifest = read(DOCS / "synthetic-study-manifest.json")
    results = collect(directory, manifest)
    check(results == read(DOCS / "synthetic-study-results.json"), "Synthetic study changed")
    trials = {}
    for entry in manifest:
        layout, case = entry["layout"], entry["case"]
        with ZipFile(directory / entry["archive"]) as z:
            trial = {stage: compact(json.loads(z.read(f"trial/{stage}/synthetic/report.json")))
                     for stage in ("reference", "selected")}
            trial["plan"] = json.loads(z.read("trial/plan.json"))["fallbackReason"]
            trial["archive"] = entry["archive"]
            trial["status"] = json.loads(z.read("trial/selected/synthetic/report.json"))["runtimeStatus"]
            trials[layout + "/" + case] = trial
    from scripts.replay_synthetic_lab import replay
    for layout, meta in read(DOCS / "s2-label-runtime.json").items():
        path = directory / f"NetPolGuard-label-{layout}-50439178083-1.zip"
        check(hashlib.sha256(path.read_bytes()).hexdigest() == meta["sha256"], "Label archive")
        with TemporaryDirectory() as folder, ZipFile(path) as z:
            root = Path(folder)
            check(all((root / n).resolve().is_relative_to(root.resolve()) for n in z.namelist()), "Unsafe path")
            z.extractall(root)
            result = replay(root / "trial", layout, "injected-label")
            check(all(meta[k] == v for k, v in result.items()), "Label evidence changed")
            trial = {stage: compact(read(root / "trial" / stage / "synthetic/report.json"))
                     for stage in ("reference", "selected")}
            trial.update(guard=result["guardScope"], plan=None, archive=path.name)
            trials[layout + "/injected-label"] = trial
    meta = read(DOCS / "rq3-teastore-50320021994.json")
    path = directory / "NetPolGuard-rq3-50320021994.zip"
    check(hashlib.sha256(path.read_bytes()).hexdigest() == meta["archiveSha256"], "TeaStore archive")
    with TemporaryDirectory() as folder, ZipFile(path) as z:
        root = Path(folder)
        check(all((root / n).resolve().is_relative_to(root.resolve()) for n in z.namelist()), "Unsafe path")
        z.extractall(root)
        result = audit(root, "case00")
        check(result == read(root / "replay.json"), "Invalid trial")
        stages = []
        for name, measurement in result["stages"].items():
            report = read(root / name / "report.json")
            check(report["runId"] == meta["stages"][name]["runId"] == measurement["runId"], name)
            stages.append(dict(rows=compact(report), seconds=read(root / name / "evidence.json")["totalDurationSeconds"]))
        patch = read(root / "proposal.json")["after"]["spec"]["ingress"]
    return dict(trials=trials, stages=stages, patch=patch)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    html = Path(__file__).with_name("study_demo.html").read_text(encoding="utf8")
    payload = json.dumps(build(args.directory), ensure_ascii=False).replace("<", "\\u003c")
    with args.output.open("x", encoding="utf8") as stream:
        stream.write(html.replace("__STUDY__", payload))
