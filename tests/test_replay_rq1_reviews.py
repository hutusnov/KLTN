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
                    c.update(category="test", reasoning="test", apiValid=True)
                    c["independentLabels"] = dict.fromkeys(c["independentLabels"], "match")
                if problem and folder == self.right:
                    problem(doc)
                write(folder / app, doc)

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
