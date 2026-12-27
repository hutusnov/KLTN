import unittest

from scripts.run_ticket_slice import inputs, FARES, steps
from scripts.rq2_synthetic import model


class FareCases(unittest.TestCase):
    def test_scope_and_faults(self):
        existing = {r["id"] for r in inputs("peer-mismatch")["tam"]["relations"]}
        for case, (target, rid, label) in FARES.items():
            data = inputs(case)
            tam = data["tam"]
            self.assertEqual(len({r["id"] for r in tam["relations"]} - existing), 10)
            self.assertEqual(len(data["plan"]["selected"]), 3)
            self.assertEqual(data["plan"]["selected"], sorted(
                r["id"] for r in tam["relations"] if r["destination"] == target))
            self.assertEqual(len(list(steps(data))), 5)
            for stage in ("before", "after"):
                items = data[stage]["items"]
                self.assertEqual(sum(x["kind"] == "Deployment" for x in items), 9)
                self.assertEqual(sum(x["kind"] == "Service" for x in items), 68)
                actual = model([x for x in items if x["kind"] in ("Deployment", "NetworkPolicy")], tam)
                drift = {r["id"]: "under-permission" if r["expected"] == "allow" else "over-permission"
                         for r in tam["relations"] if actual[r["id"]] != r["expected"]}
                self.assertEqual(drift, {rid: label} if stage == "after" and rid else {})
