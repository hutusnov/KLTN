import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from scripts.run_synthetic_lab import Trial, generate, steps


class SyntheticTrialTests(unittest.TestCase):
    def test_twenty_trial_plans(self):
        count = 0
        for split in (False, True):
            for case, files in generate(split):
                sequence = list(steps(files))
                self.assertEqual([s["stage"] for s in sequence],
                                 ["open", "baseline", "reference", "selected", "restore"])
                self.assertEqual(bool(sequence[2]["remove"]), case == "remove")
                self.assertFalse(sequence[3]["remove"])
                self.assertEqual(bool(sequence[4]["remove"]), case in ("overlap", "combined", "egress"))
                self.assertEqual(len(sequence[3]["plan"]["selectedRelations"]) == 0, case == "unchanged")
                count += 1
        self.assertEqual(count, 20)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)
        files = dict(generate(True))["remove"]
        self.sequence = list(steps(files))
        self.trial = Trial(self.path, files, "test")

    def test_existing_namespace(self):
        self.trial.kube = Mock(side_effect=[
            {"items": [{"metadata": {"name": "npg-synthetic-control-plane"}}]},
            {"status": {"numberReady": 1}}, {"items": []},
            {"items": [{"metadata": {"name": self.trial.spaces[0]}}]}])
        with self.assertRaisesRegex(ValueError, "already exists"):
            self.trial.preflight()
        self.assertTrue(all(c.args[0] == "get" for c in self.trial.kube.call_args_list))

    def test_namespace_replaced(self):
        self.trial.owned = dict.fromkeys(self.trial.spaces, "first")
        self.trial.kube = Mock(return_value={"metadata": {"uid": "second"}})
        with self.assertRaisesRegex(ValueError, "Namespace replaced"):
            self.trial.transition(self.sequence[2])
        self.assertEqual(self.trial.kube.call_count, 1)

    def test_reference_failure_restores_before_exit(self):
        self.trial.preflight = Mock()
        self.trial.transition = Mock()
        self.trial.probe = Mock(side_effect=[None, None, ValueError("probe"), None])
        with self.assertRaisesRegex(ValueError, "probe"):
            self.trial.execute(self.sequence)
        self.trial.probe.assert_called_with(self.sequence[4])
        self.trial.transition.assert_called_with(self.sequence[4])
        self.assertFalse((self.path / "comparison.json").exists())

    def test_changed_inventory_invalidates_pair(self):
        self.trial.preflight = Mock()
        self.trial.transition = Mock()
        self.trial.probe = Mock(side_effect=[None, None, ({"x": "match"}, 1, "first"),
                                            ({"x": "match"}, 1, "second"), None])
        with self.assertRaisesRegex(ValueError, "inventory changed"):
            self.trial.execute(self.sequence)
        self.trial.probe.assert_called_with(self.sequence[4])
        self.assertFalse((self.path / "comparison.json").exists())

    def test_shared_error_is_visible_even_if_strategies_agree(self):
        self.trial.preflight = Mock()
        self.trial.transition = Mock()
        labels = self.trial.files["static_labels"]
        full = dict.fromkeys(labels, "match")
        subset = {rid: full[rid] for rid in self.trial.files["plan"]["selected"]}
        self.trial.probe = Mock(side_effect=[None, None, (full, 27, "same"),
                                            (subset, len(subset) * 3, "same"), None])
        self.trial.execute(self.sequence)
        result = json.loads((self.path / "comparison.json").read_text())
        self.assertFalse(result["disagreementOnTested"])
        self.assertIsNone(result["sameDirectionRecall"])
        self.assertTrue(result["staticVsFull"])
        self.assertEqual(result["staticVsFull"], {
            rid: {"predicted": label, "observed": "match"}
            for rid, label in labels.items() if label != "match"})
