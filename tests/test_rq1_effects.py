import unittest
from scripts.rq1_effects import DOCS, digest, group, read


class EffectGroups(unittest.TestCase):
    def test_stored_partitions(self):
        data = read(DOCS / "rq1-effects.json")
        self.assertEqual(data["small"]["groups"], data["medium"]["groups"])
        for profile in ("small", "medium"):
            cases = data[profile]["cases"]
            self.assertEqual(len(cases), 18)
            for field, count in (("configuration", 18), ("connections", 11), ("observed", 5)):
                classes = group(cases, field)
                self.assertEqual(classes, data[profile]["groups"][field])
                self.assertEqual(len(classes), count)
            self.assertEqual(sorted(map(len, group(cases, "observed"))), [2, 2, 2, 6, 6])
            for r in cases.values():
                self.assertEqual(r["observed"], digest(r["drift"]))

    def test_same_alert_does_not_imply_same_connectivity(self):
        cases = read(DOCS / "rq1-effects.json")["small"]["cases"]
        for app in ("teastore", "online-boutique"):
            a, b = (cases[app + "/" + k] for k in ("extra-open-rule", "extra-peer"))
            self.assertEqual(a["drift"], b["drift"])
            self.assertNotEqual(a["connections"], b["connections"])
