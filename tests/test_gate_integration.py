"""Synthetic file-level CI integration. No GitHub, AWS, or Kubernetes calls."""
import json
import hashlib
import tarfile
from pathlib import Path
import tempfile
import unittest

from netpolguard.diff import compare
from netpolguard.documents import load_document
from netpolguard.oam import tam_digest
from scripts.pr_gate import decision

SHA = "a" * 40


def save(path, data):
    path.write_text(json.dumps(data), encoding="utf8")


def endpoint(app, number):
    return dict(namespace="kltn-s2", pod=f"{app}-{number}", uid=f"test-{number}",
                node="test-node", ip=f"192.0.2.{number}", labels={"app": app})


def fixture(folder, case, tam):
    folder.mkdir()
    plan, attempts = [], []
    for i, r in enumerate(tam["relations"], 1):
        allowed = r["source"] == "control" or case == "open" or (
            r["source"] == "frontend" and case != "blocked")
        outcome = "connected" if allowed else "timeout"
        for replica in (10, 11):
            pid = f"probe-{i}-{replica}"
            plan.append(dict(id=pid, relationId=r["id"], source=endpoint(r["source"], i),
                             destination=endpoint("api", replica), port=8080, protocol="TCP"))
            for n in (1, 2, 3):
                attempts.append(dict(probeId=pid, number=n, outcome=outcome, reason=outcome,
                                     startedAt=f"2026-01-01T00:00:0{2*n}Z",
                                     finishedAt=f"2026-01-01T00:00:0{2*n+1}Z",
                                     checks=dict(workloadsReady=True, policySettled=True,
                                                 controlsHealthy=True, listenerVerified=True)))
    oam = dict(apiVersion="netpolguard/v1alpha1", kind="ObservedAccessMatrix",
               metadata=dict(runId="synthetic-" + case, tamSha256=tam_digest(tam)),
               strategy="full-matrix", plan=plan, attempts=attempts,
               config=dict(attempts=3, timeoutSeconds=1.5, retryIntervalSeconds=0.2, settleSeconds=0))
    report = compare(tam, oam)
    code = report["exitCode"]
    if code != int(case in ("blocked", "open")):
        raise AssertionError(report["issues"])
    report.update(executionMode="runtime", runtimeExecuted=True, runtimeStatus="complete",
                  orchestration=dict(exitCode=code))
    for name, data in (("tam", tam), ("oam", oam), ("report", report)):
        save(folder / (name + ".json"), data)
    return code


class GateIntegration(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.runtime = self.root / "evidence/runtime"
        self.runtime.mkdir(parents=True)
        tam = load_document(Path(__file__).resolve().parents[1] / "examples/runtime/tam.yaml")
        steps = []
        for case in ("baseline", "blocked", "open", "restored"):
            if case == "restored":
                steps.append(dict(step="restore-baseline", exitCode=0))
            steps.append(dict(step="probe-" + case, exitCode=fixture(self.runtime / case, case, tam)))
        save(self.runtime / "verification.json", dict(steps=steps, passed=True, exitCode=0,
             baselineRestoreSucceeded=True, restoredBaselineProbed=True))
        save(self.root / "source.json", dict(commit=SHA))
        save(self.root / "cleanup.json", dict(exported=True, artifactId="synthetic",
             instances=[dict(state="terminated")]))

        self.archive = self.root / "evidence.tar.gz"
        with tarfile.open(self.archive, "w:gz") as tar:
            tar.add(self.runtime, arcname="runtime")
        save(self.root / "export-verified.json", dict(bytes=self.archive.stat().st_size,
             sha256=hashlib.sha256(self.archive.read_bytes()).hexdigest()))

    def test_controller_policy_must_match_even_after_repacking(self):
        approved = Path(__file__).resolve().parents[1] / "examples/runtime/baseline.yaml"
        path = self.runtime / "controller-baseline.yaml"
        verification = self.runtime / "verification.json"
        data = json.loads(verification.read_bytes())
        for content, expected in ((approved.read_bytes(), "success"),
                                  (approved.with_name("blocked.yaml").read_bytes(), "failure")):
            path.write_bytes(content)
            data["restorePolicySha256"] = hashlib.sha256(content).hexdigest()
            save(verification, data)
            with tarfile.open(self.archive, "w:gz") as tar:
                tar.add(self.runtime, arcname="runtime")
            save(self.root / "export-verified.json", dict(bytes=self.archive.stat().st_size,
                 sha256=hashlib.sha256(self.archive.read_bytes()).hexdigest()))
            self.assertEqual(self.state(), expected)

    def test_export_required_and_consistent(self):
        path = self.runtime / "verification.json"
        original = path.read_bytes()
        path.write_bytes(original + b" ")
        self.assertEqual(self.state(), "failure")
        path.write_bytes(original)
        data = self.archive.read_bytes()
        self.archive.write_bytes(data[:-1] + bytes([data[-1] ^ 1]))
        self.assertEqual(self.state(), "failure")
        self.archive.unlink()
        self.assertEqual(self.state(), "failure")

    def state(self):
        return decision("success", SHA, dict(suite="regression", headSha=SHA), self.root)[0]

    def test_complete_then_missing_files(self):
        self.assertEqual(self.state(), "success")
        for case in ("baseline", "blocked", "open", "restored"):
            for name in ("tam", "oam", "report"):
                with self.subTest(case=case, name=name):
                    path = self.runtime / case / (name + ".json")
                    raw = path.read_bytes()
                    path.unlink()
                    self.assertEqual(self.state(), "failure")
                    path.write_bytes(raw)

    def test_unhealthy_control_with_unchanged_success_report(self):
        path = self.runtime / "restored/oam.json"
        data = load_document(path)
        data["attempts"][0]["checks"]["controlsHealthy"] = False
        save(path, data)
        self.assertEqual(self.state(), "failure")

    def test_cross_case_substitution(self):
        path = self.runtime / "blocked/oam.json"
        path.write_bytes((self.runtime / "open/oam.json").read_bytes())
        self.assertEqual(self.state(), "failure")
