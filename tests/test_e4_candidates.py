import json
import tempfile
import unittest
from pathlib import Path

from scripts.compare_scale_reviews import review
from scripts.package_e4_review import FROZEN, package
from scripts.prepare_e4_candidates import APPS, generate, read


class E4Tests(unittest.TestCase):
    def test_cohort_and_directions(self):
        cohort = generate()
        self.assertEqual(cohort, read(FROZEN))
        self.assertFalse(cohort["independentReview"] or cohort["runtimeExecuted"] or cohort["proposalsGenerated"])
        for group in cohort["applications"]:
            rows = group["cases"]
            self.assertEqual(len({x["afterSha256"] for x in rows}), 10)
            self.assertEqual(len({x["destination"] for x in rows}), 5)
            for i, row in enumerate(rows):
                self.assertNotIn(row["mutation"]["resource"], group["excludedResources"])
                self.assertIn(row["targetRelationId"], row["preliminaryDrift"])
                self.assertEqual(set(row["preliminaryDrift"].values()),
                                 {"over-permission" if i % 2 else "under-permission"})

    def test_blank_and_incomplete_review_rejected(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work) / "review"
            package(root)
            left, right = (root / "forms" / k for k in ("slot-1", "slot-2"))
            with self.assertRaisesRegex(ValueError, "reviewer"):
                review(root, left, right, e4=True)
            for app in APPS:
                for slot in (left, right):
                    file = slot / (app + ".json")
                    form = read(file)
                    self.assertFalse(form["evaluationEligible"])
                    form.update(reviewer=slot.name, reviewedAt="test", baselineReasoning="test",
                                priorExposureToCandidateLabels=False, baselineMatchesIntent=True)
                    for item in form["cases"]:
                        self.assertEqual(set(item["independentLabels"].values()), {None})
                        item.update(category="test", apiValid=True, reasoning="test")
                    file.write_text(json.dumps(form))
            results = review(root, left, right, e4=True)
            self.assertEqual(len(results), 3)
            self.assertEqual(sum(len(r["unresolved"]) for r in results), 2640)
            (root / "inputs/train-ticket/E4-01.json").write_text("{}")
            with self.assertRaises(ValueError):
                review(root, left, right, e4=True)

class OverlapTests(unittest.TestCase):
    def test_frozen_e4_against_s2_same_tam(self):
        import csv
        from collections import Counter
        from scripts.audit_e4_overlap import compare

        rows = list(compare())
        self.assertEqual(len({r["case"] for r in rows}), 30)
        self.assertTrue(all(r["sameTarget"] and not r["samePolicy"] for r in rows))
        self.assertEqual(Counter(r["sameModeledDrift"] for r in rows),
                         {"missing-rule": 15, "extra-peer": 15})
        with FROZEN.with_name("e4-overlap.csv").open(encoding="utf8", newline="") as f:
            self.assertEqual(list(csv.DictReader(f)),
                             [{k: str(v) for k, v in r.items()} for r in rows])

    def test_location_inventory(self):
        import csv
        from scripts.e4_inventory import inventory

        rows = list(inventory())
        self.assertEqual(len({r["resource"] for r in rows}), 86)
        self.assertEqual(sum(r["priorS2"] for r in rows), 84)
        self.assertEqual(sum(r["priorCase"] for r in rows), 3)
        self.assertEqual(sum(r["priorS2"] and r["priorCase"] for r in rows), 1)
        self.assertTrue(all(r["priorCase"] or r["priorS2"] for r in rows))
        self.assertFalse(any(r["eligibleUnseen"] for r in rows))
        self.assertEqual(sum(r["candidateCount"] for r in rows), 30)
        self.assertEqual(sum(len(r["multiRelationCases"].split()) for r in rows), 7)
        with FROZEN.with_name("e4-inventory.csv").open(encoding="utf8", newline="") as f:
            self.assertEqual(list(csv.DictReader(f)),
                             [{k: str(v) for k, v in r.items()} for r in rows])
