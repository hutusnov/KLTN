from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import replay_witness_trial as trial


class ReplayWitnessTests(unittest.TestCase):
    def test_missing_case(self):
        with patch.object(trial, "read", return_value={}):
            with self.assertRaisesRegex(ValueError, "Missing cases"):
                trial.replay(Path("."))

    def test_wrong_digest(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "changed.zip").write_bytes(b"changed")
            with patch.object(trial, "read", return_value={"changed.zip": "0" * 64}):
                with self.assertRaisesRegex(ValueError, "changed.zip"):
                    trial.replay(Path(folder))

    def test_wrong_revision(self):
        run = dict(case="tea-target-mismatch", commit="other", config=trial.CONFIG)
        with patch.object(trial, "read", return_value=run):
            with self.assertRaisesRegex(ValueError, "Run identity"):
                trial.verify(Path("."), run["case"])

    def test_changed_sequence(self):
        run = dict(case="tea-target-mismatch", commit=trial.COMMIT, config=trial.CONFIG)
        with patch.object(trial, "read", side_effect=[run, []]), patch.object(
            trial, "setup", return_value={}
        ), patch.object(trial, "steps", return_value=[{"stage": "open"}]):
            with self.assertRaisesRegex(ValueError, "Sequence"):
                trial.verify(Path("."), run["case"])
