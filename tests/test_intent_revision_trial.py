from copy import deepcopy
import unittest

from scripts.intent_revision_trial import prepare, FULL, S2


class RevisionTests(unittest.TestCase):
    def test_only_two_expectations_change(self):
        for layout in ("single", "split"):
            files, seq = prepare(layout)
            target = deepcopy(files["tam"])
            target["metadata"]["revision"] = "2"
            for r in target["relations"]:
                if r["source"] == "client" and r["destination"] == "beta":
                    r["expected"] = {8080: "deny", 8081: "allow"}[r["port"]]
            self.assertEqual(target, files["revised"])
            original = deepcopy(files["before"])
            policy, = [x for x in original["items"] if x["metadata"]["name"].endswith("-two")]
            policy["spec"]["ingress"][0]["ports"][0]["port"] = 8081
            self.assertEqual(original, files["migrated"])
            self.assertEqual(seq[-1]["snapshot"], "before")

    def test_full_scope_and_reversed_order(self):
        for layout, order in (("single", [FULL, S2]), ("split", [S2, FULL])):
            _, seq = prepare(layout)
            for pair in (seq[2:4], seq[5:7]):
                self.assertEqual([s["strategy"] for s in pair], order)
                self.assertEqual({s["tam"] for s in pair}, {"revised"})
                for step in pair:
                    self.assertEqual(len(step["plan"]["selectedRelations"]), 9)
                    expected = "tam-changed" if step["strategy"] == S2 else None
                    self.assertEqual(step["plan"]["fallbackReason"], expected)

    def test_recorded_migration(self):
        import json
        from pathlib import Path

        path = Path(__file__).resolve().parents[1] / "docs/experiments/intent-revision-runtime.json"
        results = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(set(results), {"single", "split"})
        over, under = "over-permission", "under-permission"
        for result in results.values():
            stages = result["stages"]
            self.assertEqual(set(stages), {"open", "baseline", "restore", "old-intent",
                                           "before-full-matrix", "before-change-aware",
                                           "migrated-full-matrix", "migrated-change-aware"})
            for name, row in stages.items():
                expected = {}
                if name.startswith("before-"):
                    expected = {"client-beta-80": over, "client-beta-81": under}
                elif name == "old-intent":
                    expected = {"client-beta-80": under, "client-beta-81": over}
                self.assertEqual(row["drift"], expected)
                self.assertEqual(row["exitCode"], int(bool(expected)))
                self.assertEqual(row["attempts"], 9)
                self.assertEqual(row["fallback"], "tam-changed" if name.endswith("change-aware") else None)
