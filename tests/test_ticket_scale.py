import unittest

from scripts.run_ticket_slice import inputs, steps
from scripts.ticket_scale import SIZES, DASHBOARD


class ScaleTests(unittest.TestCase):
    def test_only_scale_changes(self):
        base = inputs("peer-mismatch")
        for case, size in SIZES.items():
            files = inputs(case)
            self.assertEqual(files["tam"], base["tam"])
            self.assertEqual(files["static_labels"], base["static_labels"])
            self.assertEqual(len(list(steps(files))), 5)
            for stage in ("before", "after", "opened"):
                items = files[stage]["items"]
                self.assertEqual(sum(x["spec"]["replicas"] for x in items if x["kind"] == "Deployment"), size + 3)
                for a, b in zip(items, base[stage]["items"], strict=True):
                    if a["kind"] == "Deployment" and a["metadata"]["name"] == DASHBOARD:
                        self.assertEqual(a["spec"]["replicas"], size - 5)
                        a["spec"]["replicas"] = 1
                        a["spec"]["template"]["spec"]["containers"][0]["resources"]["requests"] = dict(cpu="50m", memory="100Mi")
                    self.assertEqual(a, b)

    def test_each_replica_requires_distinct_probe(self):
        from scripts.replay_ticket_scale import verify_dashboard
        ev = dict(originalInventory={DASHBOARD: [{"uid": "a"}, {"uid": "b"}]},
                  sourceMapping=[dict(originalUID=k, probeName=k) for k in "ab"],
                  sourceInventory={DASHBOARD: [dict(name=k, uid=k+"1") for k in "ab"]},
                  samples=[dict(source=DASHBOARD, destination="ts-admin-basic-info-service",
                                sourcePod=k+"1", outcome="policy-denied") for k in "ab"])
        self.assertEqual(verify_dashboard(ev, 2, "reference"), {"a", "b"})
        with self.assertRaises(ValueError):
            verify_dashboard(ev, 2, "restore")
        ev["samples"][1]["sourcePod"] = "a1"
        with self.assertRaises(ValueError):
            verify_dashboard(ev, 2, "reference")
