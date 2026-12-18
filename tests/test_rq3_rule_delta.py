import unittest
from itertools import product

from scripts.rq3_rule_delta import classify, ports


class DeltaTests(unittest.TestCase):
    def test_all_presence_transitions(self):
        names = {1: "newExtra", 2: "restored", 3: "remainingExtra", 4: "remainingMissing",
                 5: "restored", 6: "newMissing"}
        for i, states in enumerate(product((False, True), repeat=3)):
            row = dict(src="s", dst="d", conn="TCP 80")
            result = classify(*([row] if present else [] for present in states))
            self.assertEqual([k for k, v in result.items() if v], [names[i]] if i in names else [])

    def test_protocol_remaining(self):
        def snap(conn):
            return [dict(src="a", dst="b", conn=conn)]
        result = classify(snap("TCP 80"), snap("UDP 80"), snap("TCP 80,UDP 80"))
        self.assertEqual(result["restored"], [("a", "b", "TCP", 80)])
        self.assertEqual(result["remainingExtra"], [("a", "b", "UDP", 80)])
        self.assertFalse(result["newExtra"])

    def test_unsupported_or_duplicate(self):
        self.assertEqual(ports("TCP 80,65535"), {("TCP", 80), ("TCP", 65535)})
        for value in ("TCP 65536", "TCP 0", "All Connections", "TCP 1-10"):
            with self.assertRaises(ValueError):
                ports(value)
        with self.assertRaises(ValueError):
            classify([dict(src="a", dst="b", conn="TCP 80")] * 2, [], [])
