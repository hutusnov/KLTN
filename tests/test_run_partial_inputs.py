import unittest

from scripts.run_partial_inputs import prepare, read, DOCS


class PartialLab(unittest.TestCase):
    def test_profiles(self):
        expected = read(DOCS / "s2-partial-inputs.json")["layouts"]
        orders = []
        for layout in ("single", "split"):
            files, sequence = prepare(layout)
            middle = sequence[2:-1]
            orders.append([s["stage"] for s in middle])
            self.assertEqual([s["stage"] for s in sequence[:2]], ["open", "baseline"])
            self.assertEqual(sequence[-1]["snapshot"], "before")
            self.assertTrue(sequence[-1]["remove"])
            self.assertEqual({s["snapshot"] for s in middle}, {"after"})
            for step in middle:
                if step["stage"] == "reference":
                    self.assertEqual(len(step["plan"]["selectedRelations"]), 9)
                    continue
                name = step.get("declared", "complete")
                selection = sorted(r["relationId"] for r in step["plan"]["selectedRelations"])
                self.assertEqual(selection, expected[layout][name]["selected"])
            for name, direction in (("ingress-only", "Ingress"), ("egress-only", "Egress")):
                items = files[name]["items"]
                diff = [o for o in items if o not in files["before"]["items"]]
                self.assertEqual(len(diff), 1)
                self.assertEqual(diff[0]["spec"]["policyTypes"], [direction])
                self.assertIn(diff[0], files["after"]["items"])
        self.assertEqual(orders[0], orders[1][::-1])
