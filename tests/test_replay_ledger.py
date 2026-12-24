"""Reject altered Ledger fixtures and provenance before processing runtime data."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.run_ledger import CASES, CONFIG, prepare, save
from scripts.replay_ledger import replay


class LedgerReplayTest(unittest.TestCase):
    def test_reject_altered_fixture(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "trial"
            prepare(CASES[0], root)
            (root / "after.json").write_text("{}")
            with self.assertRaisesRegex(ValueError, "after"):
                replay(root, CASES[0], "abc")

    def test_reject_wrong_commit_and_case(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "trial"
            prepare(CASES[1], root)
            save(root / "run.json", dict(commit="abc", case=CASES[1], config=CONFIG))
            with self.assertRaisesRegex(ValueError, "Run mismatch"):
                replay(root, CASES[1], "xyz")
            with self.assertRaises(ValueError):
                replay(root, CASES[0], "abc")
