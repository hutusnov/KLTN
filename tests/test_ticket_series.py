from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from scripts import replay_ticket_series as series


class ReplaySeriesTests(TestCase):
    def test_unrecognized_bundle_is_rejected_before_extraction(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "other.zip"
            path.write_bytes(b"invalid")
            with self.assertRaisesRegex(ValueError, "Archive mismatch"):
                series.run(path)

    def test_missing_or_reordered_case_detected(self):
        with TemporaryDirectory() as tmp, patch.object(series, "DOCS", Path(tmp)):
            (Path(tmp) / "rows.csv").write_text("n,pairs\n2,left|right\n", encoding="utf8")
            series.table("rows.csv", [dict(n=2, pairs=["left", "right"])])
            for entries in ([], [dict(n=2, pairs=["right", "left"])]):
                with self.assertRaisesRegex(ValueError, "rows.csv"):
                    series.table("rows.csv", entries)
