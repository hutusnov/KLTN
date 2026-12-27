import unittest

from scripts.run_ticket_slice import PLACEMENT, WORKER, PlacementTrial, TicketTrial, inputs, steps


class PlacementTests(unittest.TestCase):
    def test_only_mongo_moves(self):
        same, cross = map(inputs, PLACEMENT)
        for files in (same, cross):
            self.assertEqual(len(list(steps(files))), 5)
            self.assertEqual(files["plan"]["selected"], ["r023", "r162"])
        for key in ("tam", "open_tam", "static_labels", "controls"):
            self.assertEqual(same[key], cross[key])
        for stage in ("opened", "before", "after"):
            for a, b in zip(same[stage]["items"], cross[stage]["items"], strict=True):
                if a["kind"] == "Deployment" and a["metadata"]["name"] == "ts-config-mongo":
                    selector = a["spec"]["template"]["spec"]["nodeSelector"]
                    self.assertEqual(selector["kubernetes.io/hostname"], WORKER)
                    selector["kubernetes.io/hostname"] = WORKER + "2"
                self.assertEqual(a, b)

    def test_explicit_worker_hostnames(self):
        from scripts.run_ticket_slice import placement
        for bad in (("a", "a", "c"), ("a", "b"), ("", "b", "c"), "abc"):
            with self.assertRaisesRegex(ValueError, "distinct worker"):
                placement("config-cross", hostnames=bad)
        for case in PLACEMENT:
            custom = placement(case, hostnames=("node-a", "node-b", "node-c"))
            original = inputs(case)
            for key in ("plan", "tam", "open_tam", "controls"):
                self.assertEqual(custom[key], original[key])
            for stage in ("opened", "before", "after"):
                for item in custom[stage]["items"]:
                    if item["kind"] != "Deployment":
                        continue
                    name = item["metadata"]["name"]
                    expected = "node-a"
                    if name.startswith("ts-station-"):
                        expected = "node-c"
                    elif case == "config-cross" and name == "ts-config-mongo":
                        expected = "node-b"
                    self.assertEqual(item["spec"]["template"]["spec"]["nodeSelector"],
                                     {"kubernetes.io/hostname": expected})

    def test_single_node_guard_remains(self):
        self.assertEqual(TicketTrial.expected_nodes, ("npg-synthetic-control-plane",))
        self.assertEqual(len(PlacementTrial.expected_nodes), 4)

    def test_wrong_worker_and_identity_are_rejected(self):
        from scripts.replay_ticket_placement import route
        source = dict(node=WORKER, uid="src")
        probe = dict(node=WORKER, uid="probe", name="pod")
        target = dict(node=WORKER+"2", uid="dst")
        nodes = [dict(node=WORKER, endpoints=[dict(podUID="src", identity=1), dict(podUID="probe", identity=1)]),
                 dict(node=WORKER+"2", endpoints=[dict(podUID="dst", identity=2)])]
        sample = dict(source="ts-config-service", destination="ts-config-mongo", sourcePod="probe",
                      destinationPod="dst", port=27017, protocol="TCP", outcome="policy-denied")
        ev = dict(originalInventory={"ts-config-service": [source], "ts-config-mongo": [target]},
                  sourceInventory={"ts-config-service": [probe]}, samples=[sample],
                  sourceMapping=[dict(originalUID="src", probeName="pod")], barrierBefore=nodes, barrierAfter=nodes)
        self.assertEqual(route(ev, "config-cross", "reference")["destinationNode"], WORKER+"2")
        with self.assertRaisesRegex(ValueError, "Placement"):
            route(ev, "config-same", "reference")
        for value in (None, False, True, 0, -1, "1"):
            with self.subTest(identity=value):
                for endpoint in nodes[0]["endpoints"]:
                    endpoint["identity"] = value
                with self.assertRaisesRegex(ValueError, "Invalid Cilium identity"):
                    route(ev, "config-cross", "reference")
        for endpoint in nodes[0]["endpoints"]:
            endpoint["identity"] = 1
        probe["uid"] = source["uid"]
        sample["sourcePod"] = source["uid"]
        with self.assertRaisesRegex(ValueError, "reused Pod UID"):
            route(ev, "config-cross", "reference")
        probe["uid"] = sample["sourcePod"] = "probe"
        nodes[0]["endpoints"][1]["identity"] = 3
        with self.assertRaisesRegex(ValueError, "Probe identity"):
            route(ev, "config-cross", "reference")
