import unittest
from audit_model_runtime import check_phase
from grant_scope import outside_grant


class PhaseTests(unittest.TestCase):
    target = {"a":"under-permission"}

    def test_missing_observations(self):
        with self.assertRaises(ValueError):
            check_phase({"exitCode":0,"drift":{},"summary":{"fullyObservedRelations":2,
                         "match":2}}, self.target, "after", 3)

    def test_wrong_direction(self):
        with self.assertRaises(ValueError):
            check_phase({"exitCode":1,"drift":{"a":"over-permission"}}, self.target,"before",3)

    def test_invalid_evidence(self):
        with self.assertRaises(ValueError):
            check_phase({"exitCode":3},self.target,"after",3)

    def test_new_drift(self):
        with self.assertRaises(ValueError):
            check_phase({"exitCode":1,"drift":{"b":"under-permission"}}, self.target,"after",3)


class GrantTests(unittest.TestCase):
    def setUp(self):
        self.a = dict(source="client", destination="svc", port=4000, protocol="TCP")
        self.b = dict(self.a,source="worker")
        self.selectors = {"client":{"role":"staff"}}
        self.labels = {"worker":{"role":"staff","team":"support"}}

    def test_multiple_sources_can_match(self):
        self.assertFalse(outside_grant(self.a,self.b,self.selectors,self.labels))

    def test_other_role(self):
        self.labels["worker"]["role"] = "guest"
        self.assertTrue(outside_grant(self.a,self.b,self.selectors,self.labels))

    def test_other_endpoints(self):
        for field,value in (("port",4001),("protocol","UDP"),("destination","other")):
            with self.subTest(field=field):
                self.assertTrue(outside_grant(self.a,dict(self.b,**{field:value}),
                                              self.selectors,self.labels))
