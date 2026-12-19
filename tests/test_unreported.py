import unittest

from netpolguard.probe_planner.relation_pilot import plan_relations
from scripts.audit_input_pair import normalize
from scripts.run_overlap_retry import complete_plan, inputs


class UnreportedTests(unittest.TestCase):
    def test_same_planner_different_inputs(self):
        for split in (True, False):
            f = inputs(split, True)
            self.assertEqual(complete_plan(f)["omittedRelationIds"], ["other"])
            control = inputs(split)
            self.assertEqual(control, {k: f[k] for k in control})
            changed = [a for a, b in zip(f["applied"]["items"], f["after"]["items"]) if a != b]
            self.assertEqual(len(changed), 1)
            self.assertEqual(changed[0]["spec"]["ingress"][0]["ports"][0]["port"], 8081)
            missing = {k for k, v in f["expectedApplied"].items() if v != "match"}
            self.assertEqual(missing, {"client-beta-80", "client-beta-81"})
            for key, count in (("after", 4), ("applied", 8)):
                plan = plan_relations(f["tam"], f["before"]["items"], f[key]["items"], f["tam"])
                selected = set(plan["selected"])
                self.assertEqual(len(selected), count)
                self.assertEqual(selected & missing, missing if key == "applied" else set())

    def test_comparison_preserves_other_flags(self):
        a = ["--after", "lab/after.json", "--output", "lab/confirmation", "--attempts", "1"]
        b = ["--after", "lab/applied.json", "--output", "lab/reported", "--attempts", "1"]
        control = normalize(a, "after.json", "confirmation")
        self.assertEqual(control, normalize(b, "applied.json", "reported"))
        self.assertNotEqual(control, normalize(b[:-1] + ["2"], "applied.json", "reported"))
        with self.assertRaises(ValueError):
            normalize(a, "applied.json", "reported")
