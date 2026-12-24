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
