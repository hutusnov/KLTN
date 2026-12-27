import unittest

from scripts.tea_patch_trial import score_frozen


def report(run, drift):
    code = int(bool(drift))
    return dict(runId=run, tamSha256="tam", executionMode="runtime", strategy="full-matrix",
                runtimeExecuted=True, runtimeStatus="complete", exitCode=code,
                orchestration=dict(exitCode=code), summary=dict(totalRelations=3,
                fullyObservedRelations=3, untested=0, inconclusive=0),
                relations=[dict(relationId=k, classification=drift.get(k, "match")) for k in "abc"])


class FrozenOutcome(unittest.TestCase):
    def score(self, drift, **changes):
        original = {"a": "under-permission", "b": "under-permission"}
        rows = {"reference": dict(drift=original), "fixed": dict(drift=drift),
                "reference-extra": dict(drift={"x": "under-permission", "y": "under-permission"}),
                "fixed-extra": dict(drift={"y": "under-permission", "z": "under-permission"})}
        return score_frozen(report("before", original), dict(report("after", drift), **changes), "a", rows)

    def test_target_unfixed(self):
        score = self.score({"a": "under-permission"})
        self.assertFalse(score["targetFixed"])
        self.assertTrue(score["completeEvidence"])
        self.assertFalse(score["acceptedWithinTam"])

    def test_residual_group_member(self):
        score = self.score({"b": "under-permission"})
        self.assertTrue(score["targetFixed"])
        self.assertEqual(score["unresolved"], ["b"])
        self.assertFalse(score["acceptedWithinTam"])

    def test_new_permission(self):
        score = self.score({"c": "over-permission"})
        self.assertEqual(score["newDrift"], ["c"])
        self.assertFalse(score["acceptedWithinTam"])

    def test_outside_scope_reported_separately(self):
        score = self.score({})
        self.assertTrue(score["acceptedWithinTam"])
        self.assertEqual(score["outsideTam"], dict(persistent=["y"], introduced=["z"], resolved=["x"]))

    def test_inconsistent_exit_or_empty_run_is_rejected(self):
        for drift, code in (({}, 1), ({"b": "under-permission"}, 0), ({}, False)):
            with self.subTest(code=code, drift=drift), self.assertRaises(ValueError):
                self.score(drift, exitCode=code, orchestration=dict(exitCode=code))
        with self.assertRaises(ValueError):
            self.score({}, runId="")

    def test_unusable_input(self):
        for change in (dict(runtimeStatus="failed"), dict(tamSha256="other"), dict(runId="before"),
                       dict(strategy="change-aware"), dict(relations=[])):
            with self.assertRaises(ValueError):
                self.score({}, **change)
