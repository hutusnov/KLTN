import unittest

from scripts.rq2_overlap import ROOT, TARGETS, digest, read, snapshots


class OverlapTests(unittest.TestCase):
    def test_policy_edits_are_isolated(self):
        for app, target in TARGETS.items():
            folder = ROOT / ("applications/train-ticket/generated" if app == "train-ticket"
                             else "extended-candidates-v2/" + app)
            policies = read(folder / "baseline.json")["items"]
            original = digest(policies)
            cases = dict(snapshots(policies, target))
            self.assertEqual(original, digest(policies))
            self.assertEqual(cases["baseline"][:-1], policies)
            for mode, names in (("first", {target}), ("second", {"npg-overlap"}),
                                ("both", {target, "npg-overlap"})):
                seen = set()
                for old, new in zip(cases["baseline"], cases[mode], strict=True):
                    if old != new:
                        seen.add(old["metadata"]["name"])
                        self.assertEqual(new, {**old, "spec": {**old["spec"], "ingress": []}})
                self.assertEqual(seen, names)

    def test_saved_interactions(self):
        data = read(ROOT.parent / "docs/experiments/rq2-overlap.json")
        self.assertIs(data["runtimeExecuted"], False)
        for app, count in (("teastore", 5), ("online-boutique", 2), ("train-ticket", 11)):
            rows = data["apps"][app]["cases"]
            for mode in ("baseline", "first", "second"):
                self.assertFalse(rows[mode]["drift"])
            joint = rows["both"]
            self.assertEqual(len(joint["drift"]), count)
            self.assertEqual(set(joint["drift"].values()), {"under-permission"})
            self.assertTrue(joint["drift"].keys() <= set(joint["selected"]))
            self.assertEqual(len(joint["selected"]), count + 1)
            for mode in ("first", "second", "both"):
                self.assertIsNone(rows[mode]["fallback"])
                self.assertEqual(rows[mode]["selected"], joint["selected"])
