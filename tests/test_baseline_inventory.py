import unittest

from scripts.baseline_inventory import count, SUPPORT


class BaselineCounts(unittest.TestCase):
    def setUp(self):
        def pod(name):
            return dict(name=name+"-abc-123", uid=name, namespace="trial",
                        containers=["main"], labels={"role": name})
        self.items = [dict(kind="Deployment", metadata=dict(namespace="trial", name=k),
                           spec={}) for k in sorted(SUPPORT | {"api"})]
        for name in ("api", "absent"):
            self.items.append(dict(kind="Service", metadata=dict(namespace="trial", name=name),
                                   spec=dict(selector={"role": name})))
        self.tam = {"relations": [dict(id="edge")]}
        self.ev = dict(inventoryStable=True, status="complete", originalInventory={
            k: [pod(k)] for k in ("api", "npg-witness", "npg-outsider")},
            controlInventory=[pod("npg-sentinel")], sourceInventory={"api": [pod("probe")]},
            cleanup=[dict(name="probe-abc-123", deleted=True)], safetyBudget=dict(probePods=1))

    def test_service_and_container_counts_are_distinct(self):
        self.ev["originalInventory"]["api"][0]["containers"].append("sidecar")
        row = count(self.items, self.tam, self.ev)
        self.assertEqual((row["services"], row["selectingApp"]), (2, 1))
        self.assertEqual(row["application"], [1, 2])
        self.assertEqual(row["support"], [3, 3])
        self.assertEqual(row["probe"], [1, 1])

    def test_missing_replica(self):
        self.items[0]["spec"]["replicas"] = 2
        with self.assertRaisesRegex(ValueError, "replica mismatch"):
            count(self.items, self.tam, self.ev)

    def test_duplicate_identity(self):
        self.ev["controlInventory"][0]["uid"] = "api"
        with self.assertRaisesRegex(ValueError, "Duplicate Pod"):
            count(self.items, self.tam, self.ev)
