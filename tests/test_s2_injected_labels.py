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
