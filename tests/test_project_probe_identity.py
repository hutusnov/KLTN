import unittest

from scripts.project_probe_identity import DOCS, compare, read, source


class ProbeProjection(unittest.TestCase):
    def test_added_source(self):
        pod = {"metadata": {"namespace": "ns"}}
        src, dst = "ns/check-source[Pod]", "ns/teastore-recommender[Deployment]"
        base = [dict(src=dst, dst="external", conn="All Connections")]
        extra = [dict(src=src, dst="external", conn="All Connections")]
        self.assertEqual(compare(base, base + extra, pod), "under-permission")
        grant = dict(src=src, dst=dst, conn="TCP 8080")
        self.assertEqual(compare(base, base + extra + [grant], pod), "match")
        for invalid in (base, [grant], base + [grant, grant]):
            with self.assertRaises(ValueError):
                compare(base, invalid, pod)

    def test_source_must_be_separate(self):
        name = "teastore-recommender"
        dep = dict(kind="Deployment", metadata=dict(name=name, namespace="ns"),
                   spec=dict(template=dict(metadata=dict(labels={"a": "x"}))))
        target = dict(namespace="ns", labels={"a": "x"}, ip="a", uid="1")
        for probe in (dict(target, uid="2"), dict(target, ip="b"),
                      dict(target, uid="2", ip="b", labels={"a": "y"})):
            with self.assertRaises(ValueError):
                source([dep], dict(inventoryStable=True, sourceInventory={name: [probe]},
                                   originalInventory={name: [target]}))

    def test_distinct_runs(self):
        data = read(DOCS / "npguard-probe-identity.json")
        self.assertFalse(data["runtimeExecuted"])
        rows = data["rows"]
        self.assertEqual(len({r["runId"] for r in rows}), 36)
        self.assertEqual(sum(r["pairs"] for r in rows), 720)
        self.assertTrue(all(r["predicted"] == r["observed"] == "match" for r in rows))
