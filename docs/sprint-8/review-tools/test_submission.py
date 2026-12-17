"""Only generated miniature forms. No human responses or candidate annotations."""
import unittest
from check_submission import inspect_form


class SubmissionTests(unittest.TestCase):
    def setUp(self):
        self.template = dict(application="fixture",inputManifestSha256="token",
            cases=[dict(caseId=str(k),independentLabels={"test":None}) for k in range(9)])
        self.form = dict(self.template,reviewer="Example",reviewedAt="2026-12-17T00:00:00Z",
            baselineMatchesIntent=True,decision="pending",evaluationEligible=False,
            priorExposureToCandidateLabels="example",baselineReasoning="test",
            cases=[dict(caseId=str(k),apiValid=True,category="sample",reasoning="example",
                        uncertainties="",independentLabels={"test":"match"}) for k in range(9)])

    def validate(self):
        return inspect_form(self.form,self.template,"fixture",1)

    def test_structural_only(self):
        self.assertEqual(self.validate(),"example")

    def test_draft_wrong_manifest_or_changed_eligibility(self):
        for key,val in (("draftSlot","slot-2"),("inputManifestSha256","other"),
                        ("evaluationEligible",True),("decision","accepted"),
                        ("reviewer","Codex AI"),("reviewedAt",None)):
            with self.subTest(field=key):
                prior = self.form.copy()
                self.form[key] = val
                with self.assertRaises(ValueError):
                    self.validate()
                self.form = prior

    def test_allow_explained_uncertainty(self):
        c=self.form["cases"][0]
        c["independentLabels"]["test"]=None
        with self.assertRaises(ValueError):
            self.validate()
        c["uncertainties"]="insufficient evidence"
        self.validate()

    def test_invalid_api(self):
        self.form["cases"][0]["apiValid"]=False
        with self.assertRaises(ValueError):
            self.validate()

    def test_duplicate(self):
        self.form["cases"][0]["caseId"]="1"
        with self.assertRaises(ValueError):
            self.validate()
