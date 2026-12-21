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

    def test_single_node_guard_remains(self):
        self.assertEqual(TicketTrial.expected_nodes, ("npg-synthetic-control-plane",))
        self.assertEqual(len(PlacementTrial.expected_nodes), 4)
