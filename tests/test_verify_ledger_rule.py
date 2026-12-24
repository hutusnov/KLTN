from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from scripts.render_ledger_rule import build, BRANCH
from scripts.verify_ledger_rule import prepare, verify, CASES, read, save


class RuleTrialTest(unittest.TestCase):
    def test_disposable_only(self):
        doc = build()
        job = doc["jobs"]["trial"]
        self.assertEqual(doc["on"], {"push": {"branches": [BRANCH]}})
        self.assertIn(BRANCH, job["if"])
        self.assertEqual(job["timeout-minutes"], 25)
        self.assertEqual(job["strategy"]["matrix"]["scenario"], list(CASES))
        self.assertIn("kind delete cluster", job["steps"][-2]["run"])
        self.assertEqual(job["steps"][-1]["if"], "always()")

    def exercise(self, failure):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name) / "trial"
        files, seq = prepare(CASES[0], root)
        source = root / "reference/synthetic"
        source.mkdir(parents=True)
        for key in ("oam", "evidence"):
            save(source / (key + ".json"), {})
        old = files["after"]["items"][-2]
        proposal = dict(before=old, after=files["before"]["items"][-2], afterSha256="test")
        trial = Mock(files=files, root=root)
        stages = []

        def probe(step):
            name = step["stage"]
            stages.append(name)
            labels = dict.fromkeys(files["static_labels"], "match")
            if name in ("reference", "rollback") and name != failure:
                labels = files["static_labels"]
            if name == "patched":
                if failure == "error":
                    raise RuntimeError("probe")
                if failure == "new":
                    labels["publisher-journal-8112"] = "under-permission"
                if failure == "partial":
                    labels.pop("reader-journal-8112")
            inv = dict(originalInventory={}, controlInventory=[], endpointIdentities={}, controlConfig={},
                       policySnapshot={"namespaceLabels": {}})
            return labels, len(labels), inv

        trial.probe.side_effect = probe
        with patch("scripts.verify_ledger_rule.candidate", return_value=proposal):
            try:
                verify(trial, CASES[0], seq)
            finally:
                self.assertEqual(stages, ["open", "baseline", "reference", "patched", "rollback", "restore"])
        return read(root / "verification.json")

    def test_clean(self):
        self.assertTrue(self.exercise(None)["verifiedInTam"])

    def test_reject_incomplete_or_new_drift(self):
        for failure in ("new", "partial", "rollback"):
            with self.subTest(failure=failure), self.assertRaises(ValueError):
                self.exercise(failure)

    def test_cleanup_after_probe_error(self):
        with self.assertRaises(RuntimeError):
            self.exercise("error")
