import unittest
from unittest.mock import Mock

from scripts.run_ticket_slice import TicketTrial, NS, inputs, steps, SOURCE, read


class TicketSliceTests(unittest.TestCase):
    def test_projection(self):
        for case, expected in (("config", ["r023", "r162"]), ("station", ["r089", "r199"])):
            f = inputs(case)
            self.assertEqual(f["plan"]["selected"], expected)
            self.assertIsNone(f["plan"]["fallbackReason"])
            self.assertEqual([len(x["plan"]["selectedRelations"]) for x in steps(f)], [6, 6, 6, 2, 6])
            self.assertTrue(all(x in read(SOURCE / "tam.json")["relations"] for x in f["tam"]["relations"]))
            self.assertTrue(all(x in read(SOURCE / "app.json")["items"] for x in f["opened"]["items"]
                                if x["kind"] in ("Service", "Deployment")))
            self.assertEqual(sum(a != b for a, b in zip(f["before"]["items"], f["after"]["items"])), 1)

    def test_service_inputs(self):
        for case, drift in (("peer-mismatch", ["r110"]), ("extra-peer", ["r150"]), ("equivalent-peer", [])):
            f = inputs(case)
            self.assertEqual(f["plan"]["selected"], ["r110", "r150"])
            self.assertEqual([k for k, v in f["static_labels"].items() if v != "match"], drift)
            self.assertEqual([len(s["plan"]["selectedRelations"]) for s in steps(f)], [13, 13, 13, 2, 13])
            self.assertEqual(sum(o["kind"] == "Deployment" for o in f["opened"]["items"]), 9)
            self.assertEqual(sum(a != b for a, b in zip(f["before"]["items"], f["after"]["items"])), 1)

    def test_create_services_individually(self):
        files = inputs("peer-mismatch")
        trial = TicketTrial(None, files, "lab")
        trial.owned[NS] = "uid"
        trial.kube = Mock(return_value={"metadata": {"uid": "uid"}})
        trial.transition(next(steps(files)))
        services = [c.kwargs["body"] for c in trial.kube.call_args_list if c.args[0] == "create"]
        self.assertEqual(len(services), 68)
        self.assertTrue(all(s["kind"] == "Service" for s in services))

    def test_both_orders_one_mutation_and_restoration(self):
        from unittest.mock import patch
        files = inputs("extra-peer")
        sequence = list(steps(files))
        for reverse in (False, True):
            trial = TicketTrial(None, files, "lab")
            events = []
            trial.preflight = Mock()
            trial.transition = lambda step: events.append(("apply", step["stage"]))
            def observe(step):
                events.append(("observe", step["stage"]))
                return files["static_labels"], 13, {"stable": True}
            trial.probe = observe
            with patch("scripts.run_synthetic_lab.save"):
                trial.root = SOURCE
                trial.execute(sequence, selected_first=reverse)
            self.assertEqual([name for kind, name in events if kind == "observe"],
                ["open", "baseline", *(["selected", "reference"] if reverse else ["reference", "selected"]), "restore"])
            self.assertEqual([name for kind, name in events if kind == "apply"],
                             ["open", "baseline", "reference", "selected", "restore"])

    def test_order_comparison_rejects_duplicates_and_changed_decisions(self):
        from copy import deepcopy
        from scripts.ticket_order import compare
        row = read(SOURCE.parents[3] / "docs/experiments/ticket-web.json")["equivalent-peer"]
        with self.assertRaises(ValueError):
            compare(row, dict(row, first="reference"))
        other = dict(deepcopy(row), first="selected")
        self.assertEqual(compare(row, other)["selectedExit"], 3)
        other["stages"]["selected"]["exitCode"] = 0
        with self.assertRaises(ValueError):
            compare(row, other)
