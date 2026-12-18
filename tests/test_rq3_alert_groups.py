import unittest
from scripts.rq3_alert_groups import DOCS, read


class AlertGroups(unittest.TestCase):
    def test_retains_all_faults_and_skips(self):
        data = read(DOCS / "rq3-alert-groups.json")
        self.assertFalse(data["runtimePatchVerified"])
        self.assertFalse(data["modelExecuted"])
        reference = {r["case"]: r for r in read(DOCS / "rq3-rule-replay.json")["cases"] if r["observed"]}
        seen = set()
        for group in data["groups"]:
            for row in group["cases"]:
                name = row["case"]
                self.assertNotIn(name, seen)
                seen.add(name)
                self.assertEqual(reference[name]["observed"], {group["relation"]: group["direction"]})
                self.assertEqual(reference[name]["status"], row["status"])
                self.assertEqual(reference[name].get("afterSha256"), row.get("policyDigest"))
        self.assertEqual(seen, set(reference))

    def test_policy_and_connectivity_are_distinct(self):
        for g in read(DOCS / "rq3-alert-groups.json")["groups"]:
            patches = [r for r in g["cases"] if r["status"] == "proposed"]
            under = g["direction"] == "under-permission"
            self.assertEqual(len(g["cases"]), 6 if under else 2)
            self.assertEqual(len({r["policyDigest"] for r in patches}), 4 if under else 1)
            self.assertEqual(len({r["connectionDigest"] for r in patches}), 3 if under else 1)
            self.assertEqual({r["sameAsBaseline"] for r in patches}, {not under})
