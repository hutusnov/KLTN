import unittest
from scripts.compare_npguard import permits, project


class StaticComparisonTests(unittest.TestCase):
    def test_tcp_ports_and_unknown_format(self):
        self.assertTrue(permits("TCP 80,8080-8082", 8081))
        self.assertFalse(permits("UDP 8080", 8080))
        self.assertFalse(permits("TCP 80", 8080))
        self.assertTrue(permits("All Connections", 1))
        self.assertFalse(permits("No Connections", 80))
        with self.assertRaises(ValueError):
            permits("unparsed", 8080)

    def test_projection_ignores_self_and_retains_direction(self):
        apps = {"app": {"tam": {
            "workloads": [dict(id=x, name=x, namespace="ns") for x in ("a", "b")],
            "relations": [dict(id="r1", source="a", destination="b", protocol="TCP", port=80, expected="deny"),
                          dict(id="r2", source="b", destination="a", protocol="TCP", port=80, expected="allow"),
                          dict(id="r3", source="a", destination="a", protocol="TCP", port=80, expected="allow")]}}}
        rows = [dict(src="ns/a[Deployment]", dst="ns/b[Deployment]", conn="TCP 80")]
        self.assertEqual(project(apps, rows), {"app/r1": "over-permission", "app/r2": "under-permission"})
        for wrong in ([], rows + rows):
            with self.assertRaises(ValueError):
                project(apps, wrong)
