import unittest

from scripts.run_ticket_slice import SOURCE, inputs, read
from scripts.ticket_projection import check_subset


class WideTests(unittest.TestCase):
    def test_same_price_policy_with_added_source(self):
        small, wide = inputs("price-peer"), inputs("price-wide")
        check_subset(read(SOURCE / "tam.json"), wide["tam"])
        self.assertEqual(set(wide["static_labels"]) - set(small["static_labels"]),
                         {"r014", "r017", "r118", "r160"})
        for stage in ("before", "after"):
            retained = [o for o in wide[stage]["items"] if o in small[stage]["items"]]
            self.assertEqual(retained, small[stage]["items"])
            self.assertEqual(len(wide[stage]["items"]), len(retained) + 2)
        self.assertEqual(wide["plan"]["selected"], ["r003", "r014", "r133", "r191"])
        self.assertEqual({k: v for k, v in wide["static_labels"].items() if v != "match"},
                         {"r003": "under-permission", "r014": "under-permission"})
