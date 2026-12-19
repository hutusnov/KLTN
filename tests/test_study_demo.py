import unittest

from scripts.study_demo import compact


class DemoTests(unittest.TestCase):
    def test_unmeasured_is_not_match_and_pod_details_are_omitted(self):
        row = dict(relationId="r1", source="client", destination="api", port=8080,
                   expected="deny", classification="untested", probes=[])
        self.assertEqual(compact({"relations": [row]})["r1"][-2:], ["untested", 0])
        row.update(classification="over-permission", probes=[{"uid": "private"}])
        self.assertEqual(compact({"relations": [row]}),
                         {"r1": ["client", "api", 8080, "deny", "over-permission", 1]})
