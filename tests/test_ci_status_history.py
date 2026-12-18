import unittest

from scripts.ci_status_history import transition


class GateHistoryTests(unittest.TestCase):
    def setUp(self):
        self.job = dict(started_at="2026-11-25T04:08:52Z", completed_at="2026-11-25T04:44:01Z")
        fields = dict(context="NetPolGuard / AWS PR gate", target_url="https://github.com/hutusnov/KLTN/actions/runs/1")
        self.pending = dict(fields, created_at="2026-11-25T04:09:04Z", state="pending", id=2)
        self.final = dict(fields, created_at="2026-11-25T04:43:55Z", state="failure", id=3)

    def test_published_failure(self):
        gate = transition(dict(id=1), self.job, [self.final, self.pending])
        self.assertEqual((gate["state"], gate["seconds"]), ("failure", 2091))

    def test_wrong_context_run_time_or_status(self):
        for change in (dict(context="other"), dict(target_url="other"), dict(id=2),
                       dict(created_at="2026-11-26T04:43:55Z"), dict(state="pending")):
            with self.subTest(change=change), self.assertRaises(ValueError):
                transition(dict(id=1), self.job, [self.pending, dict(self.final, **change)])
