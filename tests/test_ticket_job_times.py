import json
import unittest
from scripts.ticket_job_times import DOCS, interval, timeline, timestamp


class TimingTest(unittest.TestCase):
    def test_archived_bounds(self):
        rows = json.loads((DOCS/"ticket-job-times.json").read_bytes())["pairs"]
        self.assertEqual(len(rows), 6)
        self.assertEqual(sum(r["job"] for r in rows.values()), 13683)
        for r in rows.values():
            self.assertLess(r["readinessPhase"], r["deployToReady"])
            for strategy in ("reference", "selected"):
                self.assertLess(r[strategy+"Window"], r[strategy+"Command"])
            self.assertLess(sum(r[k] for k in ("cluster","deployToReady","referenceCommand","selectedCommand")), r["job"])

    def test_reject_incomplete_or_naive(self):
        with self.assertRaises(ValueError):
            timestamp("2026-12-24T12:00:00")
        for conclusion in ("success", "cancelled"):
            with self.assertRaises(ValueError):
                interval(dict(started_at="2026-12-24T12:00:00Z",completed_at="2026-12-24T11:59:59Z",conclusion=conclusion))

    def test_inverted_job_chronology(self):
        def span(a,b):
            return dict(started_at=f"2026-12-24T12:00:{a}Z",completed_at=f"2026-12-24T12:00:{b}Z",conclusion="success")
        from unittest.mock import Mock
        z = Mock()
        z.read.return_value = json.dumps(dict(time=0, body=dict(kind="Namespace")))
        job = dict(span(10,59), steps=[dict(span(12,20),name="Create disposable cluster")])
        with self.assertRaisesRegex(ValueError, "Deployment order"):
            timeline(z,job,{})
