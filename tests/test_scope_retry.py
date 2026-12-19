import unittest

from scripts.audit_scope_retry import durations


class TestScopeRetry(unittest.TestCase):
    def test_nested_cli(self):
        t = dict(start=0, guardEnd=10**9, retry=2*10**9, finish=5*10**9)
        self.assertEqual(durations(t, 2.5), dict(guard=1, validation=1, retry=3, fullCLI=2.5, total=5))
        with self.assertRaises(ValueError):
            durations(t, 3.1)
        with self.assertRaises(ValueError):
            durations(dict(t, retry=1), 2.5)
