import unittest
from scripts.run_selector_trial import inputs, steps, CASES


class Transfer(unittest.TestCase):
    def test_direction_and_scope(self):
        for case in CASES:
            files = inputs(case)
            self.assertEqual(len(list(steps(files))), 5)
            labels = files["static_labels"]
            drift = {k: v for k, v in labels.items() if v != "match"}
            self.assertEqual(len(files["plan"]["selected"]), 4)
            self.assertTrue(set(drift) <= set(files["plan"]["selected"]))
            if case == "target-only":
                self.assertEqual(len(drift), 3)
                self.assertEqual(set(drift.values()), {"over-permission"})
            else:
                self.assertEqual(drift, {"client-alpha-80": "under-permission"})

    def test_single_difference(self):
        a, b = inputs("target-only"), inputs("target-retained")
        self.assertEqual(a["source"], b["source"])
        for stage in ("before", "after"):
            self.assertEqual(a[stage]["items"], b[stage]["items"][:-1])
            self.assertEqual(b[stage]["items"][-1]["metadata"]["name"], "retain-witness")
        self.assertEqual(b["before"]["items"][-1], b["after"]["items"][-1])
