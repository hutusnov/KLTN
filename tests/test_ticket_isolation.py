from unittest import TestCase

from scripts.ticket_isolation import CASES, isolation
from scripts.run_ticket_slice import inputs, steps


class IsolationTests(TestCase):
    def test_only_one_direction_opens(self):
        original = inputs("config")
        for case, (rid, src, dst, port) in CASES.items():
            f = isolation(case)
            self.assertEqual(f["tam"]["relations"][:6], original["tam"]["relations"])
            self.assertEqual(len(f["tam"]["relations"]), 8)
            self.assertEqual(f["opened"], original["opened"])
            self.assertEqual([k for k, v in f["static_labels"].items() if v != "match"], [rid])
            self.assertEqual(f["static_labels"][rid], "over-permission")
            self.assertIn(rid, f["plan"]["selected"])
            self.assertEqual(len(list(steps(f))), 5)
            changes = [(a, b) for a, b in zip(f["before"]["items"], f["after"]["items"], strict=True) if a != b]
            (before, after), = changes
            self.assertEqual(before["metadata"]["name"], "app-" + dst)
            before["spec"]["ingress"][0]["from"].append({"podSelector": {"matchLabels": {"app": src}}})
            self.assertEqual(before, after)

    def test_same_baseline(self):
        a, b = map(inputs, CASES)
        for key in ("tam", "before", "controls", "open_tam"):
            self.assertEqual(a[key], b[key])

    def test_reverse_is_not_assumed(self):
        from scripts.replay_ticket_isolation import directions
        samples = [dict(source=s, destination=d, port=p, protocol="TCP", outcome="connected")
                   for _, s, d, p in CASES.values()]
        self.assertEqual(directions("isolate-config", "selected", samples[:1]), {"lab-config": "connected"})
        with self.assertRaisesRegex(Exception, "lab-station"):
            directions("isolate-config", "reference", samples)
        with self.assertRaisesRegex(Exception, "Unexpected reverse"):
            directions("isolate-config", "selected", samples)
