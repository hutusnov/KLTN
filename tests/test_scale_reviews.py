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

    def test_unicode_reviewer_identity(self):
        import unicodedata
        self.a["reviewer"] = "Hữu Tú"
        self.b["reviewer"] = unicodedata.normalize("NFD", " HỮU   TÚ ")
        with self.assertRaisesRegex(ValueError, "Same reviewer"):
            compare(self.a, self.a, self.b)
        self.b["reviewer"] = "Hữu Tư"
        self.assertFalse(compare(self.a, self.a, self.b)["evaluationEligible"])

    def test_response_hash_uses_exact_parsed_bytes(self):
        from hashlib import sha256
        from unittest.mock import Mock
        from scripts.compare_scale_reviews import load_with_hash
        path = Mock()
        raw = '{"reviewer":"Tú"}'.encode("utf-8-sig")
        path.read_bytes.side_effect = [raw, b"{}"]
        form, fingerprint = load_with_hash(path)
        self.assertEqual(form["reviewer"], "Tú")
        self.assertEqual(fingerprint, sha256(raw).hexdigest())
        path.read_bytes.assert_called_once_with()

    def test_agreement_keeps_pending(self):
        r = compare(self.a, self.a, self.b)
        self.assertEqual(r["agreed"], 1)
        self.assertFalse(r["evaluationEligible"])
        self.assertEqual(r["decision"], "pending")

    def test_same_impossible_direction_is_not_agreement(self):
        for expected, invalid, valid in (("allow", "over-permission", "under-permission"),
                                         ("deny", "under-permission", "over-permission")):
            for f in (self.a, self.b):
                f["cases"][0]["independentLabels"]["r1"] = invalid
            report = compare(self.a, self.a, self.b, intent={"r1": expected})
            self.assertEqual(report["agreed"], 0)
            self.assertEqual(report["flags"], ["c/direction"])
            self.assertEqual(report["unresolved"][0]["incompatible"], ["left", "right"])
            self.assertEqual(report["unresolved"][0]["left"], invalid)
            self.b["cases"][0]["independentLabels"]["r1"] = valid
            report = compare(self.a, self.a, self.b, intent={"r1": expected})
            self.assertEqual(report["unresolved"][0]["incompatible"], ["left"])
            self.a["cases"][0]["independentLabels"]["r1"] = valid
            report = compare(self.a, self.a, self.b, intent={"r1": expected})
            self.assertEqual(report["agreed"], 1)
            self.assertFalse(report["evaluationEligible"])

    def test_intent_must_cover_the_form(self):
        for intent in ({}, {"r1": "unknown"}, {"r2": "allow"}):
            with self.assertRaisesRegex(ValueError, "Invalid TAM intent"):
                compare(self.a, self.a, self.b, intent=intent)

    def test_unresolved(self):
        for value in ("over-permission", None):
            self.b["cases"][0]["independentLabels"]["r1"] = value
            self.assertEqual(len(compare(self.a, self.a, self.b)["unresolved"]), 1)

    def test_sparse_drift_disagreement_is_visible(self):
        for f in (self.a, self.b):
            f["cases"][0]["independentLabels"] = {f"r{i}": "match" for i in range(20)}
        no_drift = compare(self.a, self.a, self.b)["agreement"]
        self.assertIsNone(no_drift["driftOverlap"])
        self.assertEqual(no_drift["identicalLabelCases"], ["c"])
        self.a["cases"][0]["independentLabels"]["r1"] = "under-permission"
        result = compare(self.a, self.a, self.b)
        self.assertEqual(result["agreed"], 19)
        self.assertEqual(result["agreement"]["driftOverlap"], 0)
        self.assertEqual(result["agreement"]["identicalLabelCases"], [])

    def test_overlap_retains_uncertain_and_impossible_drift(self):
        for f in (self.a, self.b):
            f["cases"][0]["independentLabels"] = dict(
                a="match", b="over-permission", c="under-permission", d="under-permission")
        self.b["cases"][0]["independentLabels"]["d"] = None
        result = compare(self.a, self.a, self.b, intent=dict(a="allow", b="deny", c="deny", d="allow"))
        report = result["agreement"]
        self.assertEqual(report["counts"], dict(bothMatch=1, bothOver=1, bothUnder=0,
                                               incompatible=1, missing=1, different=0))
        self.assertEqual(report["total"], 4)
        self.assertEqual(report["driftOverlap"], 1 / 3)
        self.assertFalse(result["evaluationEligible"])

    def test_reject_drafts_and_changed_decisions(self):
        for override in ({"draftSlot": "slot-2"}, {"decision": "approved"}):
            with self.assertRaises(ValueError):
                compare(self.a, self.a, dict(self.b, **override))
        with self.assertRaises(ValueError):
            compare(dict(self.a, decision="pending"), self.a, self.b)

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
                    self.assertEqual(len(archive.namelist()), 35)
                    for path in archive.namelist():
                        if path in ("teastore.html", "online-boutique.html"):
                            page = archive.read(path).decode()
                            packet = json.loads(page.split('id="payload">')[1].split('</script>')[0])
                            self.assertEqual(packet["slot"], slot)
                            self.assertEqual(packet["template"], json.loads(archive.read(
                                f"forms/{slot}/{Path(path).stem}.json")))
                            self.assertEqual(len(packet["files"]), 14)
                            for name, doc in packet["files"].items():
                                self.assertEqual(doc, json.loads(archive.read(f"inputs/{Path(path).stem}/{name}")))
                            continue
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

    def test_packet_rejects_shared_direction_mistakes_on_all_432_cells(self):
        import json
        import tempfile
        from pathlib import Path
        from scripts.package_rq1_review import package
        from scripts.compare_scale_reviews import review, load

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "packet"
            package(root)
            slots = [root / "forms" / k for k in ("slot-1", "slot-2")]
            for slot in slots:
                for path in slot.glob("*.json"):
                    tam = load(root / "inputs" / path.stem / "tam.json")
                    invalid = {r["id"]: "over-permission" if r["expected"] == "allow"
                               else "under-permission" for r in tam["relations"]}
                    form = load(path)
                    form.update(reviewer=slot.name, reviewedAt="test", baselineReasoning="test",
                                baselineMatchesIntent=True, priorExposureToCandidateLabels=False)
                    for case in form["cases"]:
                        case.update(category="test", reasoning="test", apiValid=True, independentLabels=invalid)
                    path.write_text(json.dumps(form))
            results = review(root, *slots)
            self.assertEqual(sum(len(r["unresolved"]) for r in results), 432)
            self.assertTrue(all(r["agreed"] == 0 and not r["evaluationEligible"] for r in results))
