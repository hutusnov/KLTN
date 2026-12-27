import unittest
from scripts.audit_scale_inventory import population, SUPPORT


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.items = []
        for name in sorted(SUPPORT) + ["sample"]:
            self.items.append(dict(kind="Deployment", metadata=dict(namespace="ns", name=name),
                                   spec=dict(replicas=1), status=dict(readyReplicas=1)))
            self.items.append(dict(kind="Pod", metadata=dict(namespace="ns", name=name+"-abc-xyz",
                                   ownerReferences=[dict(controller=True, kind="ReplicaSet", name=name+"-abc")]),
                                   spec=dict(containers=[{}]), status=dict(phase="Running",
                                   conditions=[dict(type="Ready", status="True")],
                                   containerStatuses=[dict(name="web", ready=True, imageID="sha256:abc")])))

    def test_split(self):
        result = population(self.items, "ns", {"sample": 1})
        self.assertEqual((result["applicationPods"], result["supportPods"]), (1, 3))

    def test_replica_count(self):
        with self.assertRaises(ValueError):
            population(self.items, "ns", {"sample": 2})

    def test_not_ready(self):
        self.items[-1]["status"]["conditions"][0]["status"] = "False"
        with self.assertRaises(ValueError):
            population(self.items, "ns", {"sample": 1})

    def test_wrong_namespace(self):
        self.items[-1]["metadata"]["namespace"] = "other"
        with self.assertRaises(ValueError):
            population(self.items, "ns", {"sample": 1})
