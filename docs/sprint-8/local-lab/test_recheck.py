import unittest
from recheck import check_snapshot, phase_check


class LocalChecks(unittest.TestCase):
    def setUp(self):
        self.expected = {"metadata":{"name":"policy","namespace":"sandbox"},"spec":{"ingress":[]}}
        self.identity = {"uid":"test","resourceVersion":"r"}
        items = [{"metadata":{**self.expected["metadata"],**self.identity},"spec":{"ingress":[]}},
                 {"metadata":{"namespace":"sandbox","name":"npg-sentinel-ingress"}},
                 {"metadata":{"namespace":"other","name":"policy"}}]
        controls = {"before":[{"kind":k,"healthy":True} for k in
                              ("listener","network-allow","network-deny")],
                    "after":[{"kind":k,"healthy":True} for k in ("listener","network-allow")]}
        self.e = dict(policySnapshot={"policies":items},inventory={"api":[1,2]},sourceMapping=[1,2,3],
                      samples=[dict(controlEvidence=controls) for _ in range(18)],runStartedAt="unit",
                      totalDurationSeconds=5,stageSeconds={"probeWindow":2})

    def test_complete(self):
        self.assertEqual(check_snapshot(self.e,self.expected,self.identity)["controls"],90)

    def test_wrong_resource(self):
        for key in self.identity:
            with self.assertRaises(ValueError):
                check_snapshot(self.e,self.expected,{**self.identity,key:"wrong"})

    def test_missing_control(self):
        self.e["samples"][0]["controlEvidence"]["before"].pop()
        with self.assertRaises(ValueError):
            check_snapshot(self.e,self.expected,self.identity)

    def test_unhealthy_control(self):
        self.e["samples"][0]["controlEvidence"]["after"][0]["healthy"]=False
        with self.assertRaises(ValueError):
            check_snapshot(self.e,self.expected,self.identity)

    def test_extra_sandbox_policy(self):
        self.e["policySnapshot"]["policies"].append({"metadata":{"namespace":"sandbox","name":"x"}})
        with self.assertRaises(ValueError):
            check_snapshot(self.e,self.expected,self.identity)

    def test_indeterminate_is_not_success(self):
        with self.assertRaises(ValueError):
            phase_check({"exitCode":3},{},set())

    def test_duplicate_not_a_new_measurement(self):
        with self.assertRaises(ValueError):
            phase_check({"exitCode":0,"drift":{},"runId":"old"}, {}, {"old"})
