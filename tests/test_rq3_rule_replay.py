import unittest
from unittest.mock import patch

from scripts.rq3_rule_replay import changed_connections, propose


class ReplayTests(unittest.TestCase):
    def test_connections_beyond_tam(self):
        a = dict(src="x", dst="y", conn="TCP 80")
        b = dict(src="y", dst="x", conn="UDP 80")
        self.assertEqual(changed_connections([a, b], [b, a]), [])
        result = changed_connections([a, b], [dict(a, conn="TCP 80,UDP 80")])
        self.assertEqual(len(result), 2)
        self.assertIsNone(result[1]["patched"])
        self.assertEqual(result[0]["baseline"], "TCP 80")
        with self.assertRaises(ValueError):
            changed_connections([a, a], [])

    @patch("scripts.rq3_rule_replay.drift")
    def test_missing_policy_is_not_a_control(self, drift):
        drift.return_value = {}
        self.assertEqual(propose({}, {}, [], "key", {}), ("control", None))
        alerts = {"r": "under-permission"}
        with self.assertRaises(ValueError):
            propose({}, {}, [], "key", alerts)
        drift.return_value = alerts
        self.assertEqual(propose({}, {}, [], "key", alerts), ("absent-policy", None))
