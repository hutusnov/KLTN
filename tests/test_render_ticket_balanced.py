import unittest
import yaml
from scripts.render_ticket_balanced import build, BRANCH


class BalancedTicketTests(unittest.TestCase):
    def test_limits_and_order(self):
        config = yaml.safe_load(yaml.safe_dump(build()))
        self.assertEqual(config["on"], {"push": {"branches": [BRANCH]}})
        self.assertEqual(config["permissions"], {"contents": "read"})
        job = config["jobs"]["trial"]
        self.assertIn("github.event.created == true", job["if"])
        self.assertIn("github.run_attempt == '1'", job["if"])
        self.assertEqual(job["strategy"]["max-parallel"], 2)
        rows = job["strategy"]["matrix"]["include"]
        self.assertEqual(sum(r["limit"] for r in rows), 360)
        self.assertEqual([(r["layout"], r["first"]) for r in rows],
                         [(f"scale-{n}", f) for n in (10, 25, 50) for f in ("reference", "selected")])
        self.assertNotIn("inputs.", str(job))
        measure, cleanup, upload = job["steps"][-3:]
        self.assertIn("matrix.first", measure["env"]["FIRST"])
        self.assertIn("matrix.first", upload["with"]["name"])
        self.assertIn("always()", cleanup["if"])
        self.assertEqual(upload["if"], "always()")
        self.assertIn("kind delete cluster", cleanup["run"])
