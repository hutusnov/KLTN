import unittest

from scripts.cpu_diff_check import diff, request


class DiffInputTests(unittest.TestCase):
    def test_only_changed_policy_hunk(self):
        a = dict(metadata={"name":"test"}, port=8080)
        patch = diff(a, dict(a, port=8081))
        self.assertTrue(patch.startswith("@@"))
        self.assertIn("-port: 8080", patch)
        self.assertIn("+port: 8081", patch)
        self.assertNotIn("policy.yaml", patch)
        with self.assertRaises(ValueError):
            diff(a, a)
        with self.assertRaises(ValueError):
            diff(a, dict(a, metadata={"name":"another"}))

    def test_paired_request(self):
        body = dict(options={}, messages=[{}, {"content":"{}"}])
        control = request(body, None)
        actual = request(body, "changed")
        self.assertEqual(actual["options"], {"num_ctx":8192, "num_gpu":0})
        self.assertEqual(control["options"], actual["options"])
        self.assertEqual(body["options"], {})
        self.assertEqual(control["messages"][1]["content"], "{}")
        self.assertIn("reconstructedGitDiff", actual["messages"][1]["content"])
