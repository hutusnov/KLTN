import unittest

from netpolguard.runtime.dedicated import translate
from scripts.ticket_node_fit import ROOT, DOCS, project, read


class TicketNodeFitTests(unittest.TestCase):
    def test_projection_and_limits(self):
        data = read(DOCS / "ticket-node-input.json")
        report = project(data)
        self.assertEqual(report, read(DOCS / "ticket-node-fit.json"))
        self.assertFalse(report["baselineAccepted"])
        self.assertTrue(report["nodes"]["s2-1712-small-r5"]["applicationAloneExceedsCpu"])
        for key, row in report["nodes"].items():
            if "1812" in key:
                self.assertTrue(row["requestsFit"])
                self.assertEqual(row["projectedRemaining"][::2], [1435, 27])
        data["systemRequests"].append([{"cpu": "1436m"}])
        self.assertFalse(any(x["requestsFit"] for x in project(data)["nodes"].values()))

    def test_generated_policy_subset(self):
        folder = ROOT / "applications/train-ticket/generated"
        policies = read(folder / "baseline.json")["items"] + read(folder / "control-policies.json")["items"]
        self.assertEqual(len(policies), 70)
        for p in policies:
            translate(p)
        deps = [d for d in read(folder / "app.json")["items"] if d["kind"] == "Deployment"]
        self.assertEqual(len(deps), 71)
        containers = [c for d in deps for c in d["spec"]["template"]["spec"]["containers"]]
        self.assertEqual(sum("memory" not in c.get("resources", {}).get("limits", {}) for c in containers), 25)
