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
