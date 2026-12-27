import unittest
from scripts.compare_npguard import compare_rows, permits, project


class StaticComparisonTests(unittest.TestCase):
    def test_only_teastore_self_relation_excluded(self):
        row = dict(case="a", referenceDrift='{"teastore/r008":"over","online-boutique/r008":"under"}')
        result, = compare_rows({"a": {"online-boutique/r008": "under"}}, [row])
        self.assertTrue(result["agrees"])
        self.assertEqual(result["excludedTeaStoreR008"], "over")
        self.assertFalse(compare_rows({"a": {"online-boutique/r008": "over"}}, [row])[0]["agrees"])

    def test_duplicate_reference(self):
        with self.assertRaises(ValueError):
            compare_rows({"a": {}, "b": {}}, [dict(case="a", referenceDrift="{}")] * 2)

    def test_tcp_ports_and_unknown_format(self):
        self.assertTrue(permits("TCP 80,8080-8082", 8081))
        self.assertFalse(permits("UDP 8080", 8080))
        self.assertTrue(permits("TCP 8080,UDP 8080", 8080))
        self.assertFalse(permits("TCP 80,443,UDP 8080", 8080))
        self.assertTrue(permits("UDP 80, TCP 443,8080-8082", 8081))
        with self.assertRaises(ValueError):
            permits("TCP 80,UNKNOWN 443", 80)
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

    def test_static_only_coverage_and_direction(self):
        from scripts.compare_npguard import compare_model

        key = "a/service/removed"
        plan = {"inputs": {"a": {"tam": {"relations": [
            dict(id="self", expected="allow"), dict(id="other", expected="deny")]}}},
            "cases": {key: {"selected": {"a": ["self"]}}}}
        rows = [dict(target="service", mutation="removed", selected="a/self",
                     modeledDrift="a/self a/other")]
        for direction, agrees in [("over-permission", True), ("under-permission", False)]:
            result, = compare_model(plan, {key: {"a/other": direction}}, rows, ["a/self"])
            self.assertEqual(result["agrees"], agrees)
            self.assertEqual(result["excludedModel"], {"a/self": "under-permission"})
            self.assertEqual(result["omittedByS2"], ["a/other"])
        with self.assertRaises(ValueError):
            compare_model(plan, {key: {"a/self": "under-permission"}}, rows, ["a/self"])

    def test_full_only_and_scoped_self_exclusion(self):
        from scripts.recheck_npguard_small import compare
        rows = [dict(case="x", referenceDrift='{"teastore/r008":"under-permission",'
                     '"online-boutique/r008":"under-permission"}', selectedDrift="{}")]
        result = compare({"x": {}}, rows)
        self.assertEqual(result["excludedDrift"], {"x": "under-permission"})
        self.assertEqual(result["agreements"], 0)
        self.assertEqual(result["differences"]["x"]["full"],
                         {"online-boutique/r008": "under-permission"})
        with self.assertRaises(ValueError):
            compare({"x": {}, "y": {}}, rows * 2)
