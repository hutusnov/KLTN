from collections import Counter
import unittest
from scripts.e4_npguard import FROZEN, compare, read


class CrossCheck(unittest.TestCase):
    def test_frozen_inputs(self):
        report = read(FROZEN.with_name("e4-npguard.json"))
        self.assertFalse(report["runtimeExecuted"] or report["evaluationEligible"])
        cases = {c["id"]: c for group in read(FROZEN)["applications"] for c in group["cases"]}
        extra = dict(report["simulatedR008"]["labels"])
        self.assertEqual(extra.pop("baseline"), "match")
        total = 0
        counts = Counter()
        for row in report["cases"]:
            case = cases.pop(row["case"])
            self.assertEqual(case["afterSha256"], row["afterSha256"])
            self.assertEqual(row["differences"], {})
            total += row["compared"]
            predicted = dict(row["predictedDrift"])
            if row["excluded"]:
                self.assertEqual(row["excluded"], ["r008"])
                label = extra.pop(row["case"])
                if label != "match":
                    predicted["r008"] = label
            self.assertEqual(predicted, case["preliminaryDrift"])
            counts.update(predicted.values())
        self.assertEqual((cases, extra, total), ({}, {}, 2630))
        self.assertEqual(counts, {"under-permission": 38, "over-permission": 15})

    def test_missing_is_not_confirmed(self):
        tam = dict(relations=[dict(id="a", source="x", destination="x"),
                              dict(id="b", source="x", destination="y")])
        case = dict(id="c", afterSha256="hash", preliminaryDrift={"a": "under-permission"})
        result = compare("app", tam, case, {"app/b": "over-permission"})
        self.assertEqual(result["uncoveredDrift"], ["a"])
        self.assertEqual(result["differences"], {"b": ["match", "over-permission"]})
