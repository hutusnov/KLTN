from copy import deepcopy
import unittest
from scripts.ticket_projection import check_subset, permission_delta, project_labels


class ProjectionTests(unittest.TestCase):
    def setUp(self):
        self.tam = dict(workloads=[dict(id=k, name=k, namespace="lab") for k in ("a", "b", "c")],
                        relations=[dict(id="r", source="a", destination="b", protocol="TCP", port=80)])
        self.grants = [dict(src=f"lab/{x}[Deployment]", dst="lab/b[Deployment]", conn="TCP 80")
                       for x in ("a", "c")]

    def test_only_declared_relation_is_an_alert(self):
        result = permission_delta(self.tam, self.grants, [], {"r": "under-permission"})
        self.assertEqual(result["under-permission"], dict(changed=2, declared=["r"], undeclared=1))
        self.assertEqual(project_labels(self.tam, {}), {"r": "match"})

    def test_direction_and_unknown_ids(self):
        with self.assertRaises(ValueError):
            permission_delta(self.tam, self.grants, [], {"r": "over-permission"})
        with self.assertRaises(ValueError):
            project_labels(self.tam, {"unknown": "over-permission"})

    def test_identifiers_alone_do_not_prove_projection(self):
        check_subset(self.tam, self.tam)
        for field, key, value in (("relations", "port", 81), ("relations", "id", "new"),
                                  ("workloads", "labels", {"role": "changed"})):
            changed = deepcopy(self.tam)
            changed[field][0][key] = value
            with self.assertRaisesRegex(ValueError, "TAM projection"):
                check_subset(self.tam, changed)
        with self.assertRaisesRegex(ValueError, "TAM projection"):
            check_subset(self.tam, dict(self.tam, relations=[]))
