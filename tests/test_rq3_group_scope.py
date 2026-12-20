import unittest

from scripts.rq3_group_scope import same_policy


class GroupScopeTests(unittest.TestCase):
    def test_identity_requires_equal_before_and_after(self):
        prior = dict(before={"a": 1}, after={"b": 2})
        self.assertTrue(same_policy(prior, dict(prior, method="new")))
        self.assertFalse(same_policy(prior, dict(prior, after={"b": 3})))
        with self.assertRaises(ValueError):
            same_policy(prior, dict(prior, before={"a": 2}))
