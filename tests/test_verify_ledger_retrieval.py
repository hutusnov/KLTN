import unittest
from scripts.verify_ledger_retrieval import bind, CASE
from scripts.run_ledger import ROOT, read, check
from scripts.ledger_holdout import generate
from unittest.mock import patch
from netpolguard.remediation.core import digest
import json


class RetrievalChecks(unittest.TestCase):
    def test_unpinned_response_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unapproved response"):
            bind({"message": {"content": "{}"}})

    def test_wrong_case(self):
        raw = {"message": {"content": json.dumps({"policy": {}, "explanation": "x"})}}
        with patch("scripts.verify_ledger_retrieval.read", return_value={
            "rows":[dict(case=CASE, mode="retrieval", screenPassed=True, response=digest(raw))]}):
            provider = bind(raw)
            with self.assertRaisesRegex(ValueError, "Wrong case"):
                provider({}, "port-union", {}, {})

    def test_rejected_screen(self):
        raw = {}
        with patch("scripts.verify_ledger_retrieval.read", return_value={
            "rows":[dict(case=CASE, mode="retrieval", screenPassed=False, response=digest(raw))]}):
            with self.assertRaisesRegex(ValueError, "Unapproved"):
                bind(raw)
