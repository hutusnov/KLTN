import unittest
from unittest.mock import patch
from scripts.paired_witness import schedule, FULL


class PairedWitnessTests(unittest.TestCase):
    def setUp(self):
        def snapshot(*names):
            return {"items": [dict(kind="NetworkPolicy", metadata=dict(namespace="lab", name=n), spec={})
                              for n in names]}
        self.files = dict(opened=snapshot(), before=snapshot("app"), after=snapshot(),
                          separate_before=snapshot("app", "helper"), separate_after=snapshot("helper"),
                          tam={}, open_tam={})

    @patch("scripts.paired_witness.build_plan", return_value={})
    def test_transition_to_attached(self, _):
        seq = list(schedule(self.files, False))
        self.assertEqual([s["remove"] for s in seq], [
            [], [], [("lab", "app")], [], [("lab", "helper")], [("lab", "app")], []])
        self.assertTrue(all(s["strategy"] == FULL for s in seq))

    @patch("scripts.paired_witness.build_plan", return_value={})
    def test_transition_to_separate(self, _):
        seq = list(schedule(self.files, True))
        self.assertEqual([s["snapshot"] for s in seq], [
            "opened", "before", "after", "before", "separate_before", "separate_after", "separate_before"])
        self.assertEqual(seq[4]["remove"], [])
