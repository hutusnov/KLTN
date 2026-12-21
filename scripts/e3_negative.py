"""Exercise invalid input and absent workloads before kind lab deployment."""
import json
from pathlib import Path
import subprocess
import sys
import time

import yaml

from scripts.prepare_s2 import check, read, save


def invalid():
    tam = yaml.safe_load(Path("examples/runtime/tam.yaml").read_bytes())
    tam["relations"][0]["destination"] = "unknown-destination"
    return tam


def audit(root):
    check(read(root / "bad.json") == invalid(), "Wrong invalid fixture")
    bad, absent = [read(root / (k + ".json")) for k in ("invalid", "absent")]
    check(bad["code"] == 2 and bad["result"]["status"] == "invalid" and
          bad["result"]["message"] == "Invalid TAM" and not (root / "invalid").exists(), "Input")
    evidence = read(root / "absent/evidence.json")
    report = read(root / "absent/report.json")
    check(absent["result"] == report and absent["code"] == report["orchestration"]["exitCode"] == 3
          and report["status"] == "inconclusive" and report["summary"]["untested"] == 3
          and report["summary"]["inconclusive"] == 0 and report["summary"]["totalRelations"] == 3
          and not report["runtimeExecuted"] and not report["summary"]["attemptCount"], "Readiness")
    check(evidence["status"] == "failed" and evidence["error"] == "workload-readiness timed out: No pods found for frontend"
          and not evidence.get("samples") and evidence["waits"]
          and all(w["stage"] == "workload-readiness" and not w["ready"] for w in evidence["waits"]),
          "Expected failed workload readiness")
    return dict(invalidSeconds=bad["seconds"], absentSeconds=absent["seconds"], error=evidence["error"])


def execute(root, config):
    root.mkdir()
    save(root / "bad.json", invalid())
    for label, tam in (("invalid", root / "bad.json"), ("absent", "examples/runtime/tam.yaml")):
        command = [sys.executable, "-m", "netpolguard", "probe", "--context", "kind-npg-synthetic",
                   "--kubeconfig", config, "--tam", str(tam), "--controls", "examples/runtime/controls.json",
                   "--allowed-namespaces", "kltn-s2", "--wait-timeout", "5", "--interval", "1",
                   "--output", str(root / label)]
        start = time.monotonic()
        result = subprocess.run(command, capture_output=True, timeout=60)
        save(root / (label + ".json"), dict(command=command, seconds=time.monotonic()-start,
             code=result.returncode, result=json.loads(result.stdout), stderr=result.stderr.decode()))
    save(root / "checked.json", audit(root))


if __name__ == "__main__":
    execute(Path(sys.argv[1]), sys.argv[2])
