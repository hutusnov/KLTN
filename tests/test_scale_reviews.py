import unittest
from copy import deepcopy
from scripts.compare_scale_reviews import compare


class TestReviewComparison(unittest.TestCase):
    def setUp(self):
        self.a = dict(application="sample", reviewer="A", reviewedAt="2026-12-16",
                      inputManifestSha256="mock", baselineMatchesIntent=True,
                      priorExposureToCandidateLabels=False, baselineReasoning="example",
                      evaluationEligible=False, cases=[dict(caseId="c", category="control",
                      apiValid=True, reasoning="example", uncertainties=None,
                      independentLabels={"r1":"match"})])
        self.b = dict(deepcopy(self.a), reviewer="B")

    def test_agreement_keeps_pending(self):
        r = compare(self.a, self.a, self.b)
        self.assertEqual(r["agreed"], 1)
        self.assertFalse(r["evaluationEligible"])
        self.assertEqual(r["decision"], "pending")

    def test_unresolved(self):
        for value in ("over-permission", None):
            self.b["cases"][0]["independentLabels"]["r1"] = value
            self.assertEqual(len(compare(self.a, self.a, self.b)["unresolved"]), 1)

    def test_bad_metadata(self):
        for k, value in [("reviewer"," a "),("inputManifestSha256","other"),
                         ("cases",[]),("priorExposureToCandidateLabels",None),
                         ("evaluationEligible",True)]:
            with self.assertRaises(ValueError):
                compare(self.a, self.a, dict(self.b, **{k:value}))

    def test_exposure(self):
        self.b["priorExposureToCandidateLabels"] = True
        self.assertIn("check-exposure", compare(self.a, self.a, self.b)["flags"])

    def test_api_invalid_with_labels(self):
        self.b["cases"][0]["apiValid"] = False
        with self.assertRaises(ValueError):
            compare(self.a, self.a, self.b)

class PackagedScaleTests(unittest.TestCase):
    def test_unlabeled_inputs_and_missing_relation(self):
        import tempfile
        import json
        from pathlib import Path
        from zipfile import ZipFile
        from scripts.package_rq1_review import package
        from scripts.compare_scale_reviews import review

        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "review"
            package(dest)
            for slot in ("slot-1", "slot-2"):
                with ZipFile(dest / (slot + ".zip")) as archive:
                    self.assertEqual(len(archive.namelist()), 33)
                    for path in archive.namelist():
                        self.assertTrue(path.startswith(("inputs/", "forms/" + slot + "/")) or path == "README.md")
                        if path.startswith("forms/"):
                            self.assertTrue(all(v is None for c in json.loads(archive.read(path))["cases"]
                                                for v in c["independentLabels"].values()))
            form = dest / "forms/slot-1/teastore.json"
            data = json.loads(form.read_bytes())
            data["cases"][0]["independentLabels"].pop("r001")
            form.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, "teastore"):
                review(dest, dest / "forms/slot-1", dest / "forms/slot-2")
