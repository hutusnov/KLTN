"""Rebuild OAM and check the post-restore gate from an extracted kind artifact."""
from datetime import datetime
import hashlib
from pathlib import Path
import sys

from netpolguard.documents import load_document
from netpolguard.runtime.audit import replay
from scripts.prepare_s2 import check, read, save
from scripts.pr_gate import replay_suite
from scripts.render_ci_summary import build
from scripts.run_s2_lab import EXPECTED, ROOT


def timeline(steps):
    previous = None
    durations = {}
    for item in steps:
        start, end = (datetime.fromisoformat(item[k]) for k in ("startedAt", "finishedAt"))
        name = item["step"]
        check(name not in durations and (previous is None or previous <= start) and start <= end, name)
        check(item["exitCode"] == int(name in ("probe-blocked", "probe-open")), name)
        durations[name] = round((end - start).total_seconds(), 3)
        previous = end
    required = ["apply-baseline", "probe-baseline", "apply-blocked", "probe-blocked",
                "apply-open", "probe-open", "restore-baseline", "probe-restored"]
    check([s for s in durations if s in required] == required, "Incomplete or unordered suite")
    return durations


def audit(root):
    suite = root / "evidence/runtime"
    report = build(root, "runtime")
    check(report["suiteAccepted"] and report["restoredConnectivityConfirmed"] and replay_suite(root),
          "Suite replay failed")
    check(report == read(root / "report/summary.json"), "Summary differs")
    verification = read(suite / "verification.json")
    policy = (suite / "controller-baseline.yaml").read_bytes()
    check(hashlib.sha256(policy).hexdigest() == verification["restorePolicySha256"]
          and policy == (ROOT / "examples/runtime/baseline.yaml").read_bytes().replace(b"\r\n", b"\n"),
          "Restored policy differs")
    tam = load_document(ROOT / "examples/runtime/tam.yaml")
    checks = {}
    for stage in (*EXPECTED, "restored"):
        result = replay(tam, suite / stage)
        check(result["summary"]["attemptCount"] == 18, stage)
        checks[stage] = result
    check(len({r["runId"] for r in checks.values()}) == 4, "Repeated observation")
    return dict(commit=(root / "commit.txt").read_text().strip(),
                started=verification["startedAt"], timing=report["clusterTiming"],
                seconds=report["durationSeconds"], stepSeconds=timeline(verification["steps"]),
                restorePolicySha256=verification["restorePolicySha256"],
                kubernetes=read(suite / "preflight/version.json")["serverVersion"]["gitVersion"],
                nodes=len(read(suite / "preflight/nodes.json")["items"]),
                cilium=read(suite / "preflight/cilium.json")["spec"]["template"]["spec"]["containers"][0]["image"],
                cases=checks)


if __name__ == "__main__":
    save(Path(sys.argv[2]), audit(Path(sys.argv[1])))
