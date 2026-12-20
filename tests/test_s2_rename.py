from copy import deepcopy
import unittest

from scripts.s2_rename import alias, compare, prepare, projection, remap, rename_tam


class RenameTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = prepare("small")

    def test_mapping_preserves_references_and_original(self):
        tam = self.plan["inputs"]["teastore"]["tam"]
        original = deepcopy(tam)
        mapped = rename_tam(tam)
        self.assertEqual(tam, original)
        for old, new in zip(tam["relations"], reversed(mapped["relations"]), strict=True):
            self.assertEqual(new["id"], alias("edge", old["id"]))
            for k in ("source", "destination"):
                self.assertEqual(new[k], alias("unit", old[k]))
            for k in ("expected", "port", "protocol"):
                self.assertEqual(old[k], new[k])
        renamed = projection(self.plan["before"], True)
        self.assertNotIn("teastore", str(renamed))
        self.assertNotIn("adservice", str(renamed))

    def test_wrong_selection_fails(self):
        case = deepcopy(self.plan["cases"]["teastore/missing-rule"])
        args = ("teastore", self.plan["inputs"]["teastore"]["tam"], self.plan["before"])
        self.assertEqual(compare(case, *args)["changed"], ["r010"])
        case["selected"]["teastore"] = ["r001", "r002"]
        with self.assertRaisesRegex(ValueError, "Selection changed"):
            compare(case, *args)

    def test_refuse_selectors_without_defined_mapping(self):
        for k in ("namespaceSelector", "matchExpressions"):
            with self.assertRaisesRegex(ValueError, "Unsupported selector"):
                remap({"ingress": [{"from": [{k: {}}]}]})
