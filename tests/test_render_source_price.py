import unittest
import yaml

from scripts.render_source_price import BRANCH, build


class TrialWorkflow(unittest.TestCase):
    def test_isolated_budget(self):
        spec = yaml.safe_load(yaml.safe_dump(build(), sort_keys=False, width=140))
        self.assertEqual(spec["on"], {"push": {"branches": [BRANCH]}})
        self.assertEqual(spec["permissions"], {"contents": "read"})
        self.assertEqual(set(spec["jobs"]), {"source", "price"})
        self.assertEqual(sum(j["timeout-minutes"] for j in spec["jobs"].values()), 60)
        for job in spec["jobs"].values():
            self.assertIn("github.event.created == true", job["if"])
            self.assertIn("github.run_attempt == '1'", job["if"])
            self.assertEqual(job["runs-on"], "ubuntu-24.04")
            for step in job["steps"]:
                if "uses" in step:
                    self.assertRegex(step["uses"], r"^actions/[a-z-]+@[0-9a-f]{40}$")
            self.assertTrue(any("kind delete cluster" in s.get("run", "") and
                                "always()" in s.get("if", "") for s in job["steps"]))
            self.assertEqual(job["steps"][-1]["if"], "always()")
        source, price = (spec["jobs"][k] for k in ("source", "price"))
        self.assertNotIn("strategy", source)
        self.assertEqual(price["strategy"]["matrix"], {"layout": ["price-wide"]})
        self.assertTrue(any(s.get("env", {}).get("SOURCE_PARITY") == "true" and
                            "--source-parity" in s["run"] for s in source["steps"]))
        self.assertTrue(any("audit_ticket_rule --single" in s.get("run", "") for s in price["steps"]))
