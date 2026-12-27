import unittest

from scripts.rq3_group_scope import same_policy


class GroupScopeTests(unittest.TestCase):
    def test_identity_requires_equal_before_and_after(self):
        prior = dict(before={"a": 1}, after={"b": 2})
        self.assertTrue(same_policy(prior, dict(prior, method="new")))
        self.assertFalse(same_policy(prior, dict(prior, after={"b": 3})))
        with self.assertRaises(ValueError):
            same_policy(prior, dict(prior, before={"a": 2}))

    def test_same_observation_cannot_count_twice(self):
        from scripts.check_group_transfer import check_transfer
        old = ({}, {"a": 1}, {"runId": "old"})
        for new in (({}, {"a": 1}, {"runId": "new"}), ({}, {"a": 2}, {"runId": "old"})):
            with self.assertRaisesRegex(ValueError, "separate observations"):
                check_transfer({}, old, new, [])

    def test_wrong_proposal_fails_before_scoring(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from scripts.rq3_group_scope import load_frozen
        with TemporaryDirectory() as folder:
            path = Path(folder)
            (path / "tea-rule.json").write_text('{"method":"rule-based","after":{}}')
            with self.assertRaisesRegex(ValueError, "differs from review"):
                load_frozen(path, "tea", "rule")
            with self.assertRaisesRegex(ValueError, "Unexpected comparison"):
                load_frozen(path, "other", "model")

class FrozenSnapshotTests(unittest.TestCase):
    def test_only_reviewed_policy_is_replaced(self):
        from scripts.check_group_transfer import stage_snapshot, digest
        before = dict(kind="NetworkPolicy", apiVersion="networking.k8s.io/v1",
                      metadata=dict(name="app-test", namespace="one"), spec={"ingress": []})
        after = dict(before, spec={"ingress": [{}]})
        peer = dict(before, metadata=dict(name="app-test", namespace="two"))
        proposal = dict(before=before, after=after, afterSha256=digest(after))
        source = dict(items=[peer, before])
        self.assertEqual(stage_snapshot(source, proposal, "app-test")["items"], [peer, after])
        self.assertEqual(source["items"], [peer, before])
        for items in ([before, before], [peer], [after]):
            with self.assertRaisesRegex(ValueError, "stale"):
                stage_snapshot(dict(items=items), proposal, "app-test")
        for bad in (dict(proposal, afterSha256="wrong"), dict(proposal, after=peer)):
            with self.assertRaises(ValueError):
                stage_snapshot(source, bad, "app-test")
