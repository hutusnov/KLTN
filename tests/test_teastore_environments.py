from copy import deepcopy
import unittest

from scripts.compare_teastore_environments import E1, FIXTURE, ROOT, match_stage, read, validate_inputs


class TeaStoreComparison(unittest.TestCase):
    def setUp(self):
        self.eks = read(E1)
        self.inputs = {key: read(FIXTURE / key.split("/")[-1]) for key in self.eks["inputs"]}
        self.inputs["inputs/cases.json"] = read(ROOT / "benchmarks/extended-candidates-v2/teastore/cases.json")

    def test_shared_subset_not_positional(self):
        self.inputs["inputs/cases.json"].reverse()
        common, shared = validate_inputs(self.eks, self.inputs)
        self.assertEqual(len(common), 8)
        self.assertEqual(len(shared), 3)

    def test_rejects_same_id_with_different_mutation(self):
        case = next(c for c in self.inputs["inputs/cases.json"] if c["id"] == "peer-mismatch")
        case["mutation"]["action"] = "delete-resource"
        with self.assertRaises(ValueError):
            validate_inputs(self.eks, self.inputs)

    def test_rejects_changed_controls(self):
        self.inputs["inputs/controls.json"]["listenerSource"] = "other"
        with self.assertRaises(ValueError):
            validate_inputs(self.eks, self.inputs)

    def test_equal_counts_do_not_hide_wrong_direction(self):
        stage = next(r for r in self.eks["cases"] if r["case"] == "peer-mismatch")["mutation"]
        other = deepcopy(stage)
        other["drift"]["r010"] = "over-permission"
        with self.assertRaises(ValueError):
            match_stage(stage, other)
