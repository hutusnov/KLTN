import unittest

from scripts.run_ticket_slice import inputs, steps, SOURCE, read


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
