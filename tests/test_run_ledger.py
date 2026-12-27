import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from scripts.run_ledger import CASES, Trial, prepare, execute, read
from scripts.render_ledger import build, BRANCH


class LedgerTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_unlabelled_namespace_and_frozen_inputs(self):
        for case in CASES:
            root = self.root / case
            files, seq = prepare(case, root)
            self.assertEqual([s["stage"] for s in seq], ["open", "baseline", "reference", "restore"])
            self.assertEqual(len(files["tam"]["relations"]), 12)
            trial = Trial(root, files, "dummy")
            trial.owned = {"npg-ledger": "uid"}
            trial.kube = Mock(return_value={"metadata": {"uid": "uid"}})
            for step in seq:
                trial.transition(step)
            self.assertFalse(any(call.args[0] == "patch" for call in trial.kube.call_args_list))
            with self.assertRaises(FileExistsError):
                prepare(case, root)

    def exercise(self, failure=None):
        root = self.root / CASES[0]
        files, seq = prepare(CASES[0], root)
        trial = Mock(root=root, files=files)

        def probe(step):
            fault = step["stage"] == "reference"
            if fault and failure == "error":
                raise RuntimeError("probe")
            inv = dict(originalInventory={}, controlInventory=[], controlConfig=files["controls"],
                       endpointIdentities={"uid": "new" if fault and failure == "turnover" else "old"},
                       policySnapshot={"namespaceLabels": {}})
            labels = files["static_labels"]
            if not fault or failure == "missing":
                labels = dict.fromkeys(labels, "match")
            return labels, 12, inv

        trial.probe.side_effect = probe
        try:
            execute(trial, seq)
        finally:
            self.assertEqual(trial.transition.call_args.args[0]["stage"], "restore")
            self.assertEqual(trial.probe.call_args.args[0]["stage"], "restore")
        return read(root / "observations.json")

    def test_complete(self):
        self.assertTrue(self.exercise()["stableInventory"])

    def test_restore_on_error(self):
        with self.assertRaises(RuntimeError):
            self.exercise("error")

    def test_reject_turnover(self):
        with self.assertRaises(ValueError):
            self.exercise("turnover")

    def test_reject_missing_fault(self):
        with self.assertRaises(ValueError):
            self.exercise("missing")

    def test_workflow(self):
        doc = build()
        self.assertEqual(doc["on"], {"push": {"branches": [BRANCH]}})
        job = doc["jobs"]["trial"]
        self.assertEqual(job["strategy"]["matrix"], {"scenario": list(CASES)})
        self.assertEqual(job["timeout-minutes"], 25)
        self.assertEqual(doc["permissions"], {"contents": "read"})
        self.assertNotIn("matrix.layout", str(job))
        self.assertIn("kind delete cluster", job["steps"][-2]["run"])
