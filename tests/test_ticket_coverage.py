import unittest
from scripts.ticket_runtime_coverage import summarize


class TicketCoverageTests(unittest.TestCase):
    def setUp(self):
        self.tam = {"relations": [dict(id=k, expected="allow") for k in "abc"]}
        self.row = dict(case="fault", first="reference", full=["a", "b"], selected=["a"],
                        drift={"a": "under-permission"}, selectedExit=1)

    def test_order_reversal_and_inconclusive_control(self):
        control = dict(self.row, case="control", selectedExit=3, drift={})
        data = summarize([self.row, dict(self.row, first="selected"), control], self.tam)
        self.assertEqual(data["coverage"], {"a": [3, 3, 2], "b": [3, 0, 0]})
        self.assertEqual(data["missing"], ["c"])
        self.assertEqual(data["uniqueDrift"], 1)
        self.assertEqual(data["hypotheticalExtraFullAttempts"], 2)

    def test_reject_duplicates_unknown_ids_and_unsupported_pass(self):
        for rows in ([self.row, self.row], [dict(self.row, selected=["a", "a"])],
                     [dict(self.row, full=["a", "d"])], [dict(self.row, selectedExit=0, drift={})]):
            with self.assertRaises(ValueError):
                summarize(rows, self.tam)
