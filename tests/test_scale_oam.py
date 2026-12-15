import unittest

from scripts.audit_scale_oam import CHECKS, derive


class TestObservedDrift(unittest.TestCase):
    def setUp(self):
        self.rel = dict(id="r1", expected="deny", port=80, protocol="TCP")
        self.tam = dict(relations=[self.rel])
        self.plan = dict(id="p", relationId="r1", port=80, protocol="TCP")
        self.attempt = dict(probeId="p", outcome="connected", reason="connected",
                            number=1, checks=dict.fromkeys(CHECKS, True))
        self.oam = dict(plan=[self.plan], attempts=[self.attempt])

    def test_directions(self):
        self.assertEqual(list(derive(self.tam, self.oam, True)), [("r1", "over-permission", 1)])
        self.rel["expected"] = "allow"
        self.assertEqual(list(derive(self.tam, self.oam, True)), [("r1", "match", 1)])
        self.attempt.update(outcome="timeout", reason="timeout")
        self.assertEqual(list(derive(self.tam, self.oam, True)), [("r1", "under-permission", 1)])

    def test_skip_is_not_match(self):
        empty = dict(plan=[], attempts=[])
        self.assertEqual(list(derive(self.tam, empty, False)), [("r1", "untested", 0)])
        with self.assertRaises(ValueError):
            list(derive(self.tam, empty, True))

    def test_mixed_replicas(self):
        self.oam["plan"].append(dict(self.plan, id="q"))
        self.oam["attempts"].append(dict(self.attempt, probeId="q", outcome="timeout", reason="timeout"))
        with self.assertRaises(ValueError):
            list(derive(self.tam, self.oam, True))

    def test_missing_control_or_failed_probe(self):
        for change in (dict(checks={}), dict(outcome="error", reason="error"), dict(probeId="q")):
            with self.assertRaises(ValueError):
                list(derive(self.tam, dict(self.oam, attempts=[dict(self.attempt, **change)]), True))
