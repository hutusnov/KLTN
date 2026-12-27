from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts.tea_patch_trial import FrozenTrial, TeaTrial, digest, read, validate_receipt


class PatchReceiptTests(unittest.TestCase):
    def setUp(self):
        self.body = dict(apiVersion="networking.k8s.io/v1", kind="NetworkPolicy",
                         metadata=dict(namespace="lab", name="demo"),
                         spec=dict(policyTypes=["Ingress"], podSelector={"matchLabels": {"app": "web"}}))
        response = deepcopy(self.body)
        response["metadata"].update(uid="server-id", resourceVersion="74", generation=3)
        self.receipt = dict(requestSha256=digest(self.body), response=response, receivedAt=2)

    def test_wrong_phase_identity_or_mutated_policy(self):
        for key, value in (("receivedAt", 4), ("requestSha256", "wrong")):
            with self.assertRaises(ValueError):
                validate_receipt(dict(self.receipt, **{key: value}), self.body, 1, 3)
        for key, value in (("namespace", "wrong"), ("generation", 0), ("uid", "")):
            invalid = deepcopy(self.receipt)
            invalid["response"]["metadata"][key] = value
            with self.assertRaises(ValueError):
                validate_receipt(invalid, self.body, 1, 3)
        self.receipt["response"]["spec"]["podSelector"] = {}
        with self.assertRaises(ValueError):
            validate_receipt(self.receipt, self.body, 1, 3)

    def test_record_only_the_target_apply(self):
        with TemporaryDirectory() as folder, patch.object(TeaTrial, "kube", return_value=self.receipt["response"]):
            trial = object.__new__(FrozenTrial)
            trial.root = Path(folder)
            path = trial.root / "patch-apply.json"
            trial.kube("apply", "-f", "-", body=self.body)
            self.assertFalse(path.exists())

            def transition(step):
                trial.kube("apply", "-f", "-", body={})
                self.assertFalse(path.exists())
                trial.kube("apply", "-f", "-", body=self.body)

            trial.transition = transition
            trial.apply_candidate({"stage": "fixed"}, self.body)
            self.assertIsNone(trial.pending_policy)
            self.assertEqual(validate_receipt(read(path), self.body, 0, float("inf"))["uid"], "server-id")

    def test_missing_response_fails_closed(self):
        with TemporaryDirectory() as folder:
            trial = object.__new__(FrozenTrial)
            trial.root = Path(folder)
            trial.transition = lambda step: None
            with self.assertRaises(ValueError):
                trial.apply_candidate({"stage": "fixed"}, self.body)
            self.assertIsNone(trial.pending_policy)

class VersionBindingTests(unittest.TestCase):
    def setUp(self):
        from scripts.tea_patch_trial import verify_policy_series
        self.verify = verify_policy_series
        self.receipt = dict(uid="same", resourceVersion="v2")
        base = dict(metadata=dict(namespace="lab", name="target"),
                    spec=dict(policyTypes=["Ingress"], podSelector={}))
        before = dict(base, spec=dict(base["spec"], ingress=[]))
        fixed = dict(base, spec=dict(base["spec"], ingress=[{"ports": [{"port": 80}]}]))
        self.proposal = dict(before=before, after=fixed)
        self.snapshots = {}
        for i, stage in enumerate(("reference", "fixed", "rollback", "restore"), 1):
            item = deepcopy(fixed if stage == "fixed" else base)
            item["metadata"].update(uid="same", resourceVersion=f"v{i}")
            self.snapshots[stage] = dict(policySnapshot=dict(policies=[item]))

    def test_omitted_empty_ingress_and_version(self):
        self.assertEqual(self.verify(self.snapshots, self.proposal, self.receipt)["versions"]["fixed"], "v2")
        for delta in (dict(uid="other"), dict(resourceVersion="v3")):
            with self.assertRaisesRegex(ValueError, "Admitted policy"):
                self.verify(self.snapshots, self.proposal, dict(self.receipt, **delta))

    def test_recreated_stale_and_ambiguous(self):
        for delta in (dict(uid="new"), dict(resourceVersion="v2")):
            snapshots = deepcopy(self.snapshots)
            snapshots["rollback"]["policySnapshot"]["policies"][0]["metadata"].update(delta)
            with self.assertRaisesRegex(ValueError, "replaced or stale"):
                self.verify(snapshots, self.proposal, self.receipt)
        self.snapshots["fixed"]["policySnapshot"]["policies"] *= 2
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            self.verify(self.snapshots, self.proposal, self.receipt)

    def test_unexpected_rollback(self):
        self.snapshots["rollback"]["policySnapshot"]["policies"][0]["spec"]["ingress"] = [{}]
        with self.assertRaises(ValueError):
            self.verify(self.snapshots, self.proposal, self.receipt)
