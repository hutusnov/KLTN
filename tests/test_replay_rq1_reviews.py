import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.package_rq1_review import package, write
from scripts.replay_rq1_reviews import load, run


class PendingReviewTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "packet"
        package(self.root)
        self.left, self.right = [Path(tmp.name) / k for k in ("test-a", "test-b")]

    def fixtures(self, problem=None):
        for folder in (self.left, self.right):
            for app in ("teastore.json", "online-boutique.json"):
                doc = load(self.root / "forms/slot-1" / app)
                doc.update(reviewer=folder.name, reviewedAt="fixture", priorExposureToCandidateLabels=False,
                           baselineMatchesIntent=True, baselineReasoning="synthetic test")
                for c in doc["cases"]:
                    c.update(category="test", reasoning=folder.name + " test", apiValid=True)
                    c["independentLabels"] = dict.fromkeys(c["independentLabels"], "match")
                if problem and folder == self.right:
                    problem(doc)
                write(folder / app, doc)

    @patch("scripts.replay_rq1_reviews.replay")
    def test_renamed_copy_flagged_before_reading_results(self, replay):
        def copy_notes(form):
            form["cases"].reverse()
            form["baselineReasoning"] = " SYNTHETIC   TEST "
            for case in form["cases"]:
                case["reasoning"] = "  Test-A   TEST "
        self.fixtures(copy_notes)
        from scripts.compare_scale_reviews import review
        reports = review(self.root, self.left, self.right)
        self.assertTrue(all("check-identical-reasoning" in r["flags"] for r in reports))
        with self.assertRaisesRegex(ValueError, "flagged"):
            run(self.root, self.left, self.right, None)
        replay.assert_not_called()

    @patch("scripts.replay_rq1_reviews.replay", return_value={})
    def test_complete_stays_pending(self, replay):
        self.fixtures()
        result = run(self.root, self.left, self.right, None)
        self.assertFalse(result["evaluationEligible"])
        self.assertEqual(result["decision"], "pending")
        self.assertEqual(sum(map(len, replay.call_args.kwargs["reviewed"].values())), 432)

    @patch("scripts.replay_rq1_reviews.replay")
    def test_exposure_blocks_computation(self, replay):
        self.fixtures(lambda d: d.update(priorExposureToCandidateLabels=True))
        with self.assertRaises(ValueError):
            run(self.root, self.left, self.right, None)
        replay.assert_not_called()

    @patch("scripts.replay_rq1_reviews.replay")
    def test_disagreement_blocks_computation(self, replay):
        self.fixtures(lambda d: d["cases"][0]["independentLabels"].update(r001="under-permission"))
        with self.assertRaises(ValueError):
            run(self.root, self.left, self.right, None)
        replay.assert_not_called()

    @patch("scripts.replay_rq1_reviews.replay")
    def test_different_reviewer_in_one_folder_stops_before_replay(self, replay):
        self.fixtures(lambda d: d.update(reviewer="third") if d["application"] == "teastore" else None)
        with self.assertRaisesRegex(ValueError, "Inconsistent RQ1 reviewer"):
            run(self.root, self.left, self.right, None)
        replay.assert_not_called()

    def test_normalized_names_refer_to_same_reviewer(self):
        from scripts.replay_rq1_reviews import review
        self.fixtures(lambda d: d.update(reviewer="  TEST-B  ") if d["application"] == "teastore" else None)
        self.assertEqual(len(review(self.root, self.left, self.right)), 2)

    def disputes(self):
        from scripts.replay_rq1_reviews import review, worksheet
        self.fixtures(lambda d: d["cases"][0]["independentLabels"].update(r001="under-permission"))
        doc = worksheet(self.root, review(self.root, self.left, self.right))
        self.assertEqual(len(doc["disputes"]), 2)
        self.assertTrue(all(row["resolvedLabel"] is None for row in doc["disputes"]))
        doc.update(resolvedBy="test-only", resolvedAt="fixture")
        for row in doc["disputes"]:
            row.update(resolvedLabel=row["right"], reasoning="fixture test")
        return doc

    @patch("scripts.replay_rq1_reviews.replay", return_value={})
    def test_resolved_cells_only_and_original_files_unchanged(self, replay):
        doc = self.disputes()
        paths = [p for folder in (self.left, self.right) for p in folder.glob("*.json")]
        before = [p.read_bytes() for p in paths]
        result = run(self.root, self.left, self.right, None, doc)
        values = replay.call_args.kwargs["reviewed"]
        self.assertEqual(sum(x != "match" for group in values.values() for x in group.values()), 2)
        self.assertEqual([p.read_bytes() for p in paths], before)
        self.assertEqual(result["labels"], "resolved-review-pending")
        self.assertFalse(result["evaluationEligible"])
        for app in result["responses"].values():
            self.assertEqual(app["resolved"], 1)
        self.assertIn("resolutionDigest", result)

    @patch("scripts.replay_rq1_reviews.replay")
    def test_incomplete_or_misbound_resolution_rejected(self, replay):
        from copy import deepcopy
        doc = self.disputes()
        for edit in (lambda d: d.update(responseHashes={}), lambda d: d.update(resolvedBy=" "),
                     lambda d: d["disputes"].pop(), lambda d: d["disputes"].reverse(),
                     lambda d: d["disputes"][0].update(relation="r002"),
                     lambda d: d["disputes"][0].update(reasoning=""),
                     lambda d: d["disputes"][0].update(resolvedLabel="over-permission")):
            changed = deepcopy(doc)
            edit(changed)
            with self.assertRaises(ValueError):
                run(self.root, self.left, self.right, None, changed)
        replay.assert_not_called()
