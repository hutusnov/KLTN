"""Run real cluster cases with explicit readiness and fail-closed acceptance."""
import argparse
import hashlib
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {
    "baseline": {"frontend-to-api": "match", "outsider-to-api": "match", "control-to-api": "match"},
    "blocked": {"frontend-to-api": "under-permission", "outsider-to-api": "match", "control-to-api": "match"},
    "open": {"frontend-to-api": "match", "outsider-to-api": "over-permission", "control-to-api": "match"},
}


def complete_fixture(report):
    """Only for examples/runtime: three sources, two API replicas, three trials."""
    if report["strategy"] != "full-matrix" or report["issues"] != []:
        return False
    summary = report["summary"]
    if summary["plannedProbes"] != 6 or summary["attemptCount"] != 18:
        return False
    probes, sources, destinations = set(), set(), set()
    for relation in report["relations"]:
        source = relation["relationId"].removesuffix("-to-api")
        intent = "deny" if source == "outsider" else "allow"
        if (relation["source"], relation["destination"], relation["port"], relation["protocol"],
                relation["expected"]) != (source, "api", 8080, "TCP", intent):
            return False
        observed = intent if relation["classification"] == "match" else ("deny" if intent == "allow" else "allow")
        if len(relation["probes"]) != 2:
            return False
        src, dst = set(), set()
        for probe in relation["probes"]:
            pid = probe["probeId"]
            probes.add(pid)
            src.add(probe["source"]["uid"])
            dst.add(probe["destination"]["uid"])
            if probe["observed"] != observed or [a["number"] for a in probe["attempts"]] != [1, 2, 3]:
                return False
            for attempt in probe["attempts"]:
                if attempt["probeId"] != pid or attempt["outcome"] != ("connected" if observed == "allow" else "timeout"):
                    return False
                if not all(attempt["checks"][key] is True for key in
                           ("workloadsReady", "policySettled", "controlsHealthy", "listenerVerified")):
                    return False
        if len(src) != 1 or len(dst) != 2 or not all(src | dst):
            return False
        sources.update(src)
        destinations.update(dst)
    return len(probes) == 6 and all(probes) and len(sources) == 3 and len(destinations) == 2 and sources.isdisjoint(destinations)


def assess_case(case, code, path):
    expected_code = 0 if case == "baseline" else 1
    check = {"case": case, "expectedExitCode": expected_code, "actualExitCode": code, "passed": False}
    try:
        report = json.loads(Path(path).read_text(encoding="utf-8"))
        relations = report["relations"]
        actual = {r["relationId"]: r["classification"] for r in relations}
        summary = report["summary"]
        check.update(summary=summary, classifications=actual)
        check["passed"] = (code == expected_code == report["exitCode"]
            and report.get("executionMode") == "runtime" and report.get("runtimeExecuted") is True
            and report.get("runtimeStatus") == "complete"
            and report.get("orchestration", {}).get("exitCode") == expected_code
            and len(relations) == len(actual) == 3 and actual == EXPECTED[case]
            and complete_fixture(report)
            and summary["totalRelations"] == summary["fullyObservedRelations"] == 3
            and summary["untested"] == summary["inconclusive"] == 0
            and all(summary[label] == list(actual.values()).count(label)
                    for label in ("match", "under-permission", "over-permission")))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        check["error"] = "Missing or invalid case report"
    return check


def assess_restore(root, code, completed=EXPECTED):
    result = assess_case("baseline", code, root / "restored/report.json")
    result["case"] = "restored"
    try:
        ids = [json.loads((root / name / "report.json").read_text(encoding="utf8"))["runId"]
               for name in (*completed, "restored")]
        if not all(isinstance(x, str) and x.strip() for x in ids) or len(set(ids)) != len(ids):
            raise ValueError("Duplicate measurement")
    except (OSError, KeyError, TypeError, ValueError):
        result.update(passed=False, error="Missing or repeated measurement ID")
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--context", required=True)
    parser.add_argument("--kubeconfig", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--restore-policy", type=Path)
    parser.add_argument("--restore-sha256")
    parser.add_argument("--source-parity", action="store_true", help="Dedicated single-node kind fixture only")
    args = parser.parse_args(argv)
    if args.source_parity and args.context != "kind-npg-synthetic":
        parser.error("Source comparison requires kind-npg-synthetic")
    if (args.restore_policy is None) != (args.restore_sha256 is None):
        parser.error("Specify both restore policy and digest")
    restore_path = "examples/runtime/baseline.yaml"
    if args.restore_policy is not None:
        restore_path = str(args.restore_policy.resolve())
        if hashlib.sha256(Path(restore_path).read_bytes()).hexdigest() != args.restore_sha256:
            parser.error("Controller restore policy digest mismatch")
    if not args.context.strip():
        parser.error("context must be non-empty")
    out = Path(args.output).resolve()
    try:
        out.mkdir(parents=True, exist_ok=False)
    except OSError:
        print("Output must be a writable new directory", file=sys.stderr)
        return 2
    kube = ["kubectl", "--kubeconfig", args.kubeconfig, "--context", args.context, "--request-timeout=30s"]
    records, checks = [], []
    started = datetime.now(timezone.utc).isoformat()
    failure = None
    touched = False
    restored = False

    def execute(command, name, timeout=300):
        entry = {"step": name, "startedAt": datetime.now(timezone.utc).isoformat()}
        try:
            response = subprocess.run(command, cwd=ROOT, capture_output=True, text=True,
                                      encoding="utf-8", timeout=timeout)
            code, stdout, stderr = response.returncode, response.stdout, response.stderr
        except subprocess.TimeoutExpired as exc:
            code, stdout, stderr = 124, exc.stdout or "", exc.stderr or ""
            entry["error"] = "timeout"
        except OSError as exc:
            code, stdout, stderr = 127, "", str(exc)
            entry["error"] = "command-unavailable"
        def decode(value):
            return value.decode("utf-8", errors="replace") if isinstance(value, bytes) else value
        (out / (name + ".txt")).write_text(decode(stdout) + decode(stderr), encoding="utf-8")
        entry.update(exitCode=code, finishedAt=datetime.now(timezone.utc).isoformat())
        records.append(entry)
        return code

    def probe(case):
        return execute([sys.executable, "-m", "netpolguard", "probe", "--tam", "examples/runtime/tam.yaml",
                "--context", args.context, "--kubeconfig", args.kubeconfig, "--controls", "examples/runtime/controls.json",
                "--output", str(out / case), "--timeout", "1.5", "--attempts", "3", "--trial-interval", "0.2"],
                "probe-" + case, 600)

    restore_check = None
    completed = []
    try:
        if execute([sys.executable, "-m", "netpolguard.runtime.preflight", "--context", args.context,
                    "--kubeconfig", args.kubeconfig, "--output", str(out / "preflight")], "preflight", 100):
            raise RuntimeError("Infrastructure preflight failed; fixtures were not changed")
        if args.source_parity:
            nodes = json.loads((out / "preflight/nodes.json").read_text())["items"]
            if len(nodes) != 1 or nodes[0]["metadata"]["name"] != "npg-synthetic-control-plane":
                raise RuntimeError("Expected isolated single-node kind lab")
            ns = kube + ["get", "namespace", "kltn-s2", "--ignore-not-found", "-o", "name"]
            if execute(ns, "namespace-before") or (out / "namespace-before.txt").read_text().strip():
                raise RuntimeError("Source comparison requires a fresh fixture namespace")
        touched = True  # An unsuccessful apply may still have changed some resources.
        for filename in ("app.yaml", "controls-app.yaml"):
            if execute(kube + ["apply", "-f", "examples/runtime/" + filename], "apply-" + filename):
                raise RuntimeError("Fixture apply failed")
        if execute(kube + ["rollout", "status", "deployment", "-n", "kltn-s2", "--timeout=180s"], "readiness"):
            raise RuntimeError("Workloads not ready")
        if args.source_parity:
            from scripts.source_parity import prepare_clients
            prepare_clients(kube, execute, out)
        for case in EXPECTED:
            if execute(kube + ["apply", "-f", "examples/runtime/" + case + ".yaml"], "apply-" + case):
                raise RuntimeError("Policy apply failed")
            code = probe(case)
            completed.append(case)
            checks.append(assess_case(case, code, out / case / "report.json"))
            if not checks[-1]["passed"]:
                raise RuntimeError("Unexpected result for " + case)
    except (RuntimeError, OSError, ValueError, KeyError) as exc:
        failure = str(exc)
    finally:
        if touched:
            try:
                if args.restore_policy is not None:
                    raw = Path(restore_path).read_bytes()
                    if hashlib.sha256(raw).hexdigest() != args.restore_sha256:
                        raise ValueError("Controller restore policy changed")
                    copy = out / "controller-baseline.yaml"
                    with copy.open("xb") as stream:
                        stream.write(raw)
                    restore_path = str(copy)
                restored = execute(kube + ["apply", "-f", restore_path], "restore-baseline") == 0
            except (OSError, ValueError) as exc:
                failure = failure or str(exc)
            if not restored and failure is None:
                failure = "Baseline restoration failed"
            if restored and completed and (failure is None or args.restore_policy is not None):
                restore_check = assess_restore(out, probe("restored"), completed)
                if not restore_check["passed"]:
                    failure = failure or "Restored baseline connectivity not confirmed"
            execute(kube + ["get", "pods", "-n", "kltn-s2", "-o", "json"], "pods-after")
        if args.source_parity and failure is None and restored and restore_check and restore_check["passed"]:
            from scripts.source_parity import collect_clients
            try:
                collect_clients(kube, execute, out)
            except (OSError, ValueError, KeyError, TypeError) as exc:
                failure = "Source comparison: " + str(exc)
        passed = (failure is None and restored and restore_check is not None and restore_check["passed"]
                  and len(checks) == len(EXPECTED) and all(c["passed"] for c in checks))
        report = {"startedAt": started, "timeUTC": datetime.now(timezone.utc).isoformat(),
                  "python": platform.python_version(), "context": args.context, "steps": records, "checks": checks,
                  "restorePolicySha256": args.restore_sha256, "baselineRestoreSucceeded": restored, "restoredBaselineProbed": restore_check is not None,
                  "restoreCheck": restore_check,
                  "failure": failure, "passed": passed, "exitCode": 0 if passed else 1}
        (out / "verification.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return report["exitCode"]


if __name__ == "__main__":
    raise SystemExit(main())
