import unittest
from scripts.ticket_ci_stages import DOCS, job_times, read, stamp


class JobTimeTests(unittest.TestCase):
    def setUp(self):
        self.job = read(DOCS / "ticket-ci-jobs.json")[0]

    def test_job_and_cluster_differ(self):
        times = job_times(self.job)
        self.assertEqual(times["cluster"], 79)
        self.assertEqual(times["job"], 562)
        self.assertGreater(times["job"], times["cluster"] + times["experiment"])

    def test_invalid_bounds_and_missing_timezone(self):
        with self.assertRaises(ValueError):
            stamp("2026-12-20T00:00:00")
        self.job["completed_at"] = self.job["started_at"]
        with self.assertRaisesRegex(ValueError, "order"):
            job_times(self.job)

    def test_teardown_failure(self):
        step, = [s for s in self.job["steps"] if s["name"] == "Record status and remove cluster"]
        step["conclusion"] = "failure"
        with self.assertRaisesRegex(ValueError, "remove cluster"):
            job_times(self.job)
