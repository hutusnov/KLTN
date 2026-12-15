import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.audit_scale_method import CONFIG, strata, verify_block, verify_pair


class MethodTests(unittest.TestCase):
    def test_separate_time_limits_and_order(self):
        row = {
            "profile": "medium",
            "round": 2,
            "application": "teastore",
            "order": ["full-matrix", "change-aware"],
            "reductionPct": 10,
            "ssmLimitSeconds": 14200,
        }
        long = {**row, "ssmLimitSeconds": 28600, "round": 3}
        self.assertEqual(
            len(strata([row, long, {**long, "order": long["order"][::-1]}])), 3
        )

    def test_different_driver_fails(self):
        with (
            patch.object(Path, "read_bytes", return_value=b"changed"),
            self.assertRaises(ValueError),
        ):
            verify_block(Path("fake"))

    def test_probe_timeout_change_rejected(self):
        reads = [{"effectiveConfig": CONFIG}] * 2 + [
            {"effectiveConfig": {**CONFIG, "timeoutSeconds": 2}}
        ]
        with (
            patch("scripts.audit_scale_method.read", side_effect=reads),
            self.assertRaises(ValueError),
        ):
            verify_pair(Path("fake"), 0, "teastore")
