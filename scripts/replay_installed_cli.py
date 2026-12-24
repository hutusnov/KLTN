"""Replay archived single-application trials using only an installed CLI."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


def labels(report):
    return sorted((r["relationId"], r["classification"]) for r in report["relations"])


def replay(cli, archive, digest, dest):
    if sha256(archive.read_bytes()).hexdigest() != digest:
        raise ValueError("Archive checksum mismatch")
    dest.mkdir()
    env = {k: v for k, v in os.environ.items() if k.upper() not in ("PYTHONPATH", "PYTHONHOME")}
    env["PYTHONNOUSERSITE"] = "1"
    results = {}
    with ZipFile(archive) as z, TemporaryDirectory() as work:
        for name in ("tam.json", "before.json", "after.json"):
            Path(work, name).write_bytes(z.read("trial/" + name))
        for stage in ("baseline", "reference", "selected", "restore"):
            prefix = f"trial/{stage}/synthetic/"
            Path(work, "oam.json").write_bytes(z.read(prefix + "oam.json"))
            expected = json.loads(z.read(prefix + "report.json"))
            args = [str(cli.resolve()), "run-offline", "--tam", "tam.json", "--oam", "oam.json",
                    "--output-dir", str((dest / stage).resolve())]
            if stage == "selected":
                args += ["--strategy", "change-aware", "--selection-rule", "relation-endpoints-v1",
                         "--baseline-tam", "tam.json", "--before", "before.json", "--after", "after.json"]
            proc = subprocess.run(args, cwd=work, env=env, capture_output=True, timeout=120)
            if proc.returncode not in (0, 1, 3):
                raise ValueError((stage, proc.returncode, proc.stderr.decode(errors="replace")))
            summary = json.loads(proc.stdout)
            out = Path(summary["outputDirectory"])
            report = json.loads((out / "report.json").read_bytes())
            if not (summary["executionMode"] == "offline-replay" and
                    json.loads((out / "run.json").read_bytes())["runtimeExecuted"] is False and
                    proc.returncode == summary["exitCode"] == report["exitCode"] == expected["exitCode"] and
                    labels(report) == labels(expected) and len(labels(report)) > 0):
                raise ValueError(f"Replay mismatch at {stage}")
            results[stage] = dict(exitCode=proc.returncode, counts=Counter(v for _, v in labels(report)),
                                  drift=[k for k, v in labels(report) if v not in ("match", "untested")])
    return dict(archive=archive.name, sha256=digest, runtimeExecuted=False, stages=results)


if __name__ == "__main__":
    cli, archive, digest, dest = sys.argv[1:]
    result = replay(Path(cli), Path(archive), digest, Path(dest))
    Path(dest, "summary.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")
