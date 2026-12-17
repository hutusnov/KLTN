import unittest

from scripts.audit_paired_identity import distinct_endpoints


class DedicatedEndpoints(unittest.TestCase):
    def test_same_workload_separate_pods(self):
        app = {"api": [{"uid": "a", "ip": "10.0.0.1"}, {"uid": "b", "ip": "10.0.0.2"}]}
        distinct_endpoints(app, {"api": [{"uid": "p", "ip": "10.0.0.3"}]})
        for uid, ip in [("b", "10.0.0.3"), ("p", "10.0.0.2")]:
            with self.assertRaisesRegex(ValueError, "shares"):
                distinct_endpoints(app, {"api": [{"uid": uid, "ip": ip}]})

    def test_ip_alias_or_duplicate_probe(self):
        app = {"api": [{"uid": "a", "ip": "fd00::1"}]}
        with self.assertRaisesRegex(ValueError, "shares"):
            distinct_endpoints(app, {"api": [{"uid": "p", "ip": "fd00:0:0:0:0:0:0:1"}]})
        with self.assertRaisesRegex(ValueError, "Repeated"):
            distinct_endpoints(app, {"api": [{"uid": "p", "ip": "fd00::2"}] * 2})
