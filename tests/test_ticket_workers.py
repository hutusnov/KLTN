import unittest

from scripts.prepare_ticket_workers import prepare


class WorkerInventoryTests(unittest.TestCase):
    def setUp(self):
        self.machines = {f"10.0.0.{i}": f"vm-{i}" for i in range(1, 5)}
        self.items = []
        for i, ip in enumerate(self.machines, 1):
            labels = {"kubernetes.io/hostname": f"host-{i}"}
            if i == 1:
                labels["node-role.kubernetes.io/control-plane"] = ""
            self.items.append(dict(metadata=dict(name=f"node-{i}", uid=str(i), labels=labels),
                                   spec=dict(providerID=f"cloud:///vm-{i}"),
                                   status=dict(nodeInfo=dict(bootID=str(i)),
                                               conditions=[dict(type="Ready", status="True")],
                                               addresses=[dict(type="InternalIP", address=ip)])))

    def build(self):
        return prepare(dict(items=self.items), self.machines)

    def test_order_and_mapping(self):
        result = self.build()
        self.items.reverse()
        self.assertEqual(self.build(), result)
        for case, expected in (("config-same", "host-2"), ("config-cross", "host-3")):
            mongo, = [d for d in result["cases"][case]["after"]["items"]
                      if d["kind"] == "Deployment" and d["metadata"]["name"] == "ts-config-mongo"]
            self.assertEqual(mongo["spec"]["template"]["spec"]["nodeSelector"]["kubernetes.io/hostname"],
                             expected)

    def test_reused_machine(self):
        self.machines["10.0.0.3"] = "vm-2"
        with self.assertRaisesRegex(ValueError, "VM IDs"):
            self.build()

    def test_shared_kernel(self):
        self.items[2]["status"]["nodeInfo"]["bootID"] = "2"
        with self.assertRaisesRegex(ValueError, "boot"):
            self.build()

    def test_wrong_provider(self):
        self.items[1]["spec"]["providerID"] = "cloud:///vm-5"
        with self.assertRaisesRegex(ValueError, "Provider"):
            self.build()

    def test_unavailable_worker(self):
        self.items[1]["spec"]["unschedulable"] = True
        with self.assertRaisesRegex(ValueError, "Cordoned"):
            self.build()
