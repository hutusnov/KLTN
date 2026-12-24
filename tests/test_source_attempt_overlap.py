import unittest
from scripts.source_attempt_overlap import count


class SourceOverlapTests(unittest.TestCase):
    def setUp(self):
        self.sample = dict(startedAt="1970-01-01T00:00:01+00:00",
                           endedAt="1970-01-01T00:00:02+00:00", rawOutcome="timeout")

    def test_boundary_is_not_positive_overlap(self):
        rows = [dict(start=a, end=b, outcome="timeout") for a, b in [(0, 1), (2, 3), (1.5, 1.5)]]
        self.assertEqual(count([self.sample], rows), {"timeout/noOverlap": 1})

    def test_count_attempt_once_and_keep_disagreement(self):
        rows = [dict(start=1, end=1.1, outcome="timeout"), dict(start=1.7, end=2, outcome="timeout")]
        self.assertEqual(count([self.sample], rows), {"timeout/agree": 1})
        rows[1]["outcome"] = "connected"
        self.assertEqual(count([self.sample], rows), {"timeout/different": 1})

    def test_crossing_start_or_end_is_positive_overlap(self):
        for start, end in ((0.8, 1.1), (1.9, 2.1)):
            rows = [dict(start=start, end=end, outcome="timeout")]
            self.assertEqual(count([self.sample], rows), {"timeout/agree": 1})
