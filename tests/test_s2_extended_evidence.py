import unittest
from collections import Counter
from unittest.mock import patch
import json

from scripts.s2_extended_evidence import BASE, coverage


class ExtendedEvidenceTests(unittest.TestCase):
    def test_scopes(self):
        rows = coverage(BASE)
        self.assertEqual(Counter(r["kindMissingRule"] for r in rows),
                         {"outside-two-trials": 37, "under-permission": 5, "match": 2})
        self.assertEqual([r["relation"] for r in rows if r["npGuard"] == "excluded"],
                         ["teastore/r008"])

    def test_untested_cannot_count_as_match(self):
        original = json.loads

        def altered(data):
            record = original(data)
            if isinstance(record, dict) and "comparison" in record:
                record["comparison"]["untested"].append("r024")
            return record

        with patch("scripts.s2_extended_evidence.json.loads", side_effect=altered):
            with self.assertRaisesRegex(ValueError, "online-boutique/r024"):
                coverage(BASE)
