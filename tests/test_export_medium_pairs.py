import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.export_medium_pairs import tested_relations as collect_relations


class MediumCoverageTests(unittest.TestCase):
    def setUp(self):
        self.oam = dict(plan=[dict(id="p1", relationId="r001"), dict(id="p2", relationId="r001")],
                        attempts=[dict(probeId=p) for p in ("p1", "p1", "p2")])

    def collect(self):
        with patch("scripts.export_medium_pairs.read", return_value=self.oam):
            return collect_relations(Path("sample"))

    def test_replicas_and_retries_keep_app_identity(self):
        self.assertEqual(self.collect(), ({"teastore/r001", "online-boutique/r001"}, 6))

    def test_missing_attempt(self):
        self.oam["attempts"].pop()
        with self.assertRaisesRegex(ValueError, "Plan/attempt mismatch"):
            self.collect()

    def test_duplicate_plan_id(self):
        self.oam["plan"][1]["id"] = "p1"
        with self.assertRaisesRegex(ValueError, "Duplicate probe"):
            self.collect()
