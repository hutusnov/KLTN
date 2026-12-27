import unittest
from scripts.audit_probe_placement import reconcile


class ProbePlacement(unittest.TestCase):
    def test_replica_swap_preserves_totals_but_fails_identity(self):
        expected = {i: ("api", "lab", i) for i in ("a", "b")}
        maps = [dict(namespace="lab", originalUID=i, probeName=i) for i in expected]
        probes = {"api": [dict(namespace="lab", name=i, node=i) for i in expected]}
        cleanup = [dict(namespace="lab", name=i, deleted=True) for i in expected]
        self.assertEqual(reconcile(expected, probes, maps, cleanup), {"a": 1, "b": 1})
        with self.assertRaisesRegex(ValueError, "cleanup"):
            reconcile(expected, probes, maps, cleanup[:1])
        with self.assertRaisesRegex(ValueError, "mapping"):
            reconcile(expected, probes, [maps[0], maps[0]], cleanup)
        probes["api"][0]["node"], probes["api"][1]["node"] = "b", "a"
        with self.assertRaisesRegex(ValueError, "placement"):
            reconcile(expected, probes, maps, cleanup)

    def test_empty_application_cannot_hide_samples_or_repeat(self):
        from scripts.s2_probe_cost import measure
        from netpolguard.oam import tam_digest
        tam = {"relations": []}
        e = dict(runId="empty", selection=dict(tamSha256=tam_digest(tam), relationIds=[]),
                 status="not-run", reason="empty-logical-plan")
        seen = set()
        self.assertEqual(measure(e, tam, seen, False), (0, 0))
        with self.assertRaises(ValueError):
            measure(e, tam, seen, False)
        with self.assertRaises(ValueError):
            measure(e, tam, set(), True)
        with self.assertRaises(ValueError):
            measure(dict(e, samples=[{}]), tam, set(), False)

    def test_recompute_costs_by_scale(self):
        import csv
        from pathlib import Path
        with (Path(__file__).resolve().parents[1] / "docs/experiments/s2-probe-cost.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 180)
        self.assertEqual(len({(r["profile"], r["round"], r["index"]) for r in rows}), 180)
        for profile, totals in [("small", [1710, 315, 7470, 360]), ("medium", [4050, 495, 42570, 2160])]:
            group = [r for r in rows if r["profile"] == profile]
            self.assertEqual(len(group), 90)
            self.assertEqual([sum(int(r[k]) for r in group) for k in
                              ("fullPods", "s2Pods", "fullAttempts", "s2Attempts")], totals)
