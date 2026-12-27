import unittest
from scripts.replica_sampling import project, DOCS, read


class ReplicaSampling(unittest.TestCase):
    def test_reversing_replicas_changes_sample_only(self):
        tam = {"relations": [dict(id="frontend-to-api", expected="allow")]}
        oam = dict(plan=[dict(id=i, source={"node": i}, relationId="frontend-to-api") for i in "ab"],
                   attempts=[dict(probeId="a", outcome="connected"), dict(probeId="b", outcome="timeout")])
        a, b = [project(tam, oam, "source", order) for order in ("ab", "ba")]
        self.assertEqual(a["full"], b["full"])
        self.assertEqual(a["full"], b["keepA"])
        self.assertEqual(a["keepA"], {})
        oam["plan"][1]["source"]["node"] = "a"
        with self.assertRaisesRegex(ValueError, "Invalid path"):
            project(tam, oam, "source", "ab")

    def test_omitted_alerts_only_for_asymmetric_paths(self):
        data = read(DOCS / "replica-sampling.json")
        lost = [(r["layout"], r["stage"]) for r in data["stages"] if r["full"] != r["keepA"]]
        self.assertCountEqual(lost, [("one-api", "blocked"), ("one-api", "open"), ("one-source", "blocked")] * 2)
        self.assertTrue(all(r["keepB"] == r["full"] for r in data["stages"]))
        self.assertEqual((data["fullAttempts"], data["sampledAttempts"]), (150, 90))
