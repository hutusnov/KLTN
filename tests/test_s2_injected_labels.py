import unittest

from netpolguard.runtime.runner import run
from scripts.s2_injected_labels import fixture


class InjectedLabels(unittest.TestCase):
    def test_empty_scope_is_not_success(self):
        for split in (False, True):
            with self.subTest(split=split):
                tam, _, _, (static, live) = fixture(split)
                self.assertEqual(static, [])
                self.assertEqual(live, sorted(r["id"] for r in tam["relations"] if r["destination"] == "beta"))
                _, report, evidence = run(tam, object(), "offline", strategy="change-aware",
                                          relation_ids=static)
                self.assertEqual(evidence["status"], "not-run")
                self.assertFalse(report["runtimeExecuted"])
                self.assertEqual(report["orchestration"]["exitCode"], 3)

    def test_two_layouts_one_added_policy(self):
        from scripts.run_label_trial import inputs, steps
        for split in (False, True):
            files = inputs(split)
            before, after = (files[k]["items"] for k in ("before", "after"))
            self.assertEqual(before, after[:-1])
            self.assertEqual(after[-1]["spec"]["podSelector"], {"matchLabels": {"injected": "yes"}})
            self.assertEqual(sum(v == "over-permission" for v in files["static_labels"].values()), 2)
            seq = list(steps(files))
            self.assertEqual(seq[3]["plan"]["selectedRelations"], [])
            self.assertEqual(seq[4]["remove"], [(after[-1]["metadata"]["namespace"], "extra-access")])
