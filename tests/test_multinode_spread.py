import unittest
from scripts.audit_multinode import replica_outcomes


class SpreadTests(unittest.TestCase):
    def test_asymmetric_outcome_and_missing_pair(self):
        tam = dict(relations=[dict(id="r", expected="allow")])
        e = dict(originalInventory=dict(api=[dict(node=n, uid=n) for n in "ab"]))
        o = dict(plan=[dict(id=n, destination=dict(uid=n), relationId="r") for n in "ab"],
                 attempts=[dict(probeId="a", outcome="connected"), dict(probeId="b", outcome="timeout")])
        self.assertEqual(replica_outcomes(tam, e, o), {"a": {}, "b": {"r": "under-permission"}})
        o["plan"].pop()
        with self.assertRaises(ValueError):
            replica_outcomes(tam, e, o)
        e["originalInventory"]["api"][1]["node"] = "a"
        with self.assertRaisesRegex(ValueError, "distinct"):
            replica_outcomes(tam, e, o)
