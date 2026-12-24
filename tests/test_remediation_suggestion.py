import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import yaml

from netpolguard.remediation.suggestion import digest, load_document, prepare, render


class SuggestionTests(unittest.TestCase):
    def setUp(self):
        path = Path(__file__).resolve().parents[1] / "examples/runtime/model-proposals/blocked"
        self.p = load_document(path / "proposal.json")
        self.t = json.loads(load_document(path / "inference-request.json")["messages"][1]["content"])["tam"]
        self.source = yaml.safe_dump(self.p["before"]).encode()
        self.v = dict(status="verified-suggestion", accepted=True, humanReviewRequired=True, newDrift=[],
                      exitCode=0, apiAccepted=True, targetFixed=True, completeEvidence=True,
                      allIntentRestored=True, restored=True, restoredStateProbed=True, restoredStateMatches=True,
                      targetRelationId=self.p["targetRelationId"], proposalSha256=digest(self.p),
                      candidateSha256=self.p["afterSha256"], tamSha256=self.p["tamSha256"])

    def test_reject_incomplete_and_mismatched_verification(self):
        for field in self.v:
            bad = self.v.copy()
            del bad[field]
            with self.subTest(field=field), self.assertRaises(ValueError):
                render(self.t, self.p, bad, self.source)
        with self.assertRaises(ValueError):
            render(self.t, dict(self.p, explanation="altered"), self.v, self.source)

    def test_preserve_comments_and_metadata(self):
        modified = dict(self.p["before"], metadata=dict(self.p["before"]["metadata"], labels={"x":"y"}))
        for source in (b"# note\n"+self.source, yaml.safe_dump(modified).encode(), self.source+b"---\n{}"):
            with self.assertRaises(ValueError):
                render(self.t, self.p, self.v, source)

    def test_local_git_snapshot(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch("netpolguard.remediation.suggestion.subprocess.check_output",
                       side_effect=[b"a"*40, b"100644 blob object\tpolicy.yaml\n", self.source]):
                prepare("a"*40, "policy.yaml", self.t, self.p, self.v, root/"out")
            text = (root/"out/suggestion.md").read_text()
            self.assertEqual(yaml.safe_load("\n".join(text.splitlines()[1:-1])), self.p["after"])
            self.assertFalse(load_document(root/"out/review.json")["posted"])
            with self.assertRaises(ValueError):
                prepare("0"*40, "policy.yaml", self.t, self.p, self.v, root/"stale")

    def test_tracked_yaml_from_head(self):
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        name = "examples/runtime/blocked.yaml"
        with TemporaryDirectory() as tmp, patch("netpolguard.remediation.suggestion.render",
                                               return_value="fixture") as render_mock:
            prepare(commit, name, self.t, self.p, self.v, Path(tmp)/"out")
            self.assertEqual(render_mock.call_args.args[-1], subprocess.check_output(["git", "show", "HEAD:"+name]))

    def test_wider_scope_withholds_suggestion(self):
        relation = dict(self.t["relations"][0], id="another-port", port=8081)
        wide = dict(self.t, relations=[*self.t["relations"], relation])
        with TemporaryDirectory() as tmp, patch("netpolguard.remediation.suggestion.subprocess.check_output",
                side_effect=[b"a"*40, b"100644 blob object\tpolicy.yaml\n", self.source]*2):
            root = Path(tmp)
            args = ("a"*40, "policy.yaml", self.t, self.p, self.v)
            with self.assertRaisesRegex(ValueError, "Unmeasured"):
                prepare(*args, root/"held", review_tam=wide)
            self.assertFalse((root/"held/suggestion.md").exists())
            report = load_document(root/"held/review.json")
            self.assertEqual(report["status"], "additional-review-required")
            missing, = report["scopeReview"]["unmeasuredAtSelectedDestinations"]
            self.assertEqual(missing["relationId"], "another-port")
            prepare(*args, root/"same", review_tam=self.t)
            self.assertTrue((root/"same/suggestion.md").is_file())
            self.assertEqual(load_document(root/"same/review.json")["status"], "local-suggestion")
