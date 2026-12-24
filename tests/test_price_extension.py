import unittest
from unittest.mock import patch

from scripts.replay_price_extension import DOCS, extend, inputs, read


class PriceExtension(unittest.TestCase):
    def setUp(self):
        files = inputs("price-wide")
        self.tam = files["tam"]
        self.old, = [d for d in files["after"]["items"] if d["metadata"]["name"] == "app-ts-price-service"]
        self.alerts = [dict(r, relationId=r["id"], classification="under-permission")
                       for r in self.tam["relations"] if r["id"] in ("r003", "r014")]

    def propose(self):
        def observed(tam, oam, policy, rid):
            return {"relations": self.alerts}, policy, next(a for a in self.alerts if a["id"] == rid)
        with patch("scripts.replay_price_extension.context", observed), patch(
                "netpolguard.remediation.core.context", observed):
            return extend(self.tam, {}, self.old, "r003")["after"]

    def test_preserves_grant(self):
        policy = self.propose()
        self.assertEqual(policy["spec"]["ingress"][:1], self.old["spec"]["ingress"])
        self.assertEqual(policy, read(DOCS / "rq3-price-extension.json")["policy"])
        self.alerts.reverse()
        self.assertEqual(policy, self.propose())

    def test_reject_mixed_group(self):
        self.alerts[1]["classification"] = "over-permission"
        with self.assertRaisesRegex(ValueError, "one group"):
            self.propose()

    def test_reject_different_destination(self):
        self.alerts[1]["destination"] = "different"
        with self.assertRaisesRegex(ValueError, "one group"):
            self.propose()

    def test_wide_trial_rejects_narrow_tam_or_wrong_alerts(self):
        from scripts.run_ticket_rule import price_extension
        faults = dict.fromkeys(("r003", "r014"), "under-permission")
        with self.assertRaisesRegex(ValueError, "wide price TAM"):
            price_extension(inputs("price-peer"), {}, faults)
        with patch("scripts.audit_remediation_history.drift", return_value=faults):
            with self.assertRaisesRegex(ValueError, "Wrong price faults"):
                price_extension(inputs("price-wide"), {}, {"r003": "under-permission"})

    def test_trial_rejects_different_candidate(self):
        from scripts.run_ticket_rule import price_extension
        faults = dict.fromkeys(("r003", "r014"), "under-permission")
        with patch("scripts.audit_remediation_history.drift", return_value=faults), patch(
                "scripts.replay_price_extension.extend", return_value={"afterSha256": "altered"}), patch(
                "scripts.replay_price_extension.validate_proposal", return_value=(self.old, self.propose())):
            with self.assertRaisesRegex(ValueError, "Unrecognized grouped"):
                price_extension(inputs("price-wide"), {}, faults)

    def test_manual_suite_keeps_original_scope(self):
        import yaml
        import json
        import re
        from scripts.run_ticket_rule import CASES
        workflow = DOCS.parents[1] / ".github/workflows/ticket-rule.yml"
        config = yaml.load(workflow.read_text(encoding="utf8"), Loader=yaml.BaseLoader)
        suite = config["on"]["workflow_dispatch"]["inputs"]["suite"]
        self.assertEqual(suite["default"], "original")
        self.assertEqual(suite["options"], ["original", "price-wide"])
        trial = config["jobs"]["trial"]
        expr = trial["strategy"]["matrix"]["layout"]
        self.assertIn("inputs.suite == 'price-wide'", expr)
        self.assertEqual([json.loads(v) for v in re.findall(r"'(\[.*?\])'", expr)],
                         [["price-wide"], list(CASES)])
        self.assertTrue(any("audit_ticket_rule --single" in s.get("run", "") for s in trial["steps"]))
