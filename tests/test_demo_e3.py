import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import demo_e3
from scripts.package_e3_demo import package


class DemoE3(unittest.TestCase):
    def test_unknown_archive_rejected_before_writing(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "other.zip"
            path.write_bytes(b"other")
            out = path.parent / "demo"
            with self.assertRaisesRegex(ValueError, "Unexpected E3 archive"):
                package(path, out)
            self.assertFalse(out.exists())

    def test_incomplete_series_not_presented(self):
        with TemporaryDirectory() as tmp, patch.object(demo_e3, "ROOT", Path(tmp)):
            path = Path(tmp) / "docs/experiments/e3-series.json"
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps(dict(run="50699326478", trials={"1": {}})))
            with self.assertRaises(ValueError):
                demo_e3.main()

    def test_missing_raw_data(self):
        with TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                demo_e3.demonstrate(Path(tmp))
