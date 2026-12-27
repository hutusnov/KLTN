import tempfile
import unittest
from pathlib import Path
from scripts.replay_multinode_archives import DOCS, read, verify


class ReplayArchives(unittest.TestCase):
    def test_bad_archive_stops_before_extraction(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            name = next(iter(read(DOCS / "multinode-archives.json")))
            (root / name).write_bytes(b"incomplete")
            with self.assertRaisesRegex(ValueError, "Archive mismatch"):
                verify(root)

    def test_guard_is_not_a_tcp_attempt(self):
        data = read(DOCS / "multinode-totals.json")
        self.assertEqual(len(data["runs"]), 7)
        totals = data["totals"]
        self.assertEqual(totals["emptyChecks"], 2)
        self.assertEqual(totals["controls"], 5 * (totals["fullAttempts"] + totals["s2Attempts"]))
        for key, value in totals.items():
            self.assertEqual(sum(run.get(key, 0) for run in data["runs"].values()), value)
