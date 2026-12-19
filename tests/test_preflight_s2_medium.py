import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import tarfile
import unittest

from scripts.preflight_s2_medium import DOCS, assignments, frozen, manifest, read


class MediumArchive(unittest.TestCase):
    def test_missing_files(self):
        self.assertIn("scripts/replay_s2_ec2.py", manifest()["files"])
        with TemporaryDirectory() as temp:
            archive = Path(temp) / "empty.tar.gz"
            with tarfile.open(archive, "w:gz"):
                pass
            with self.assertRaisesRegex(ValueError, "Incomplete"):
                frozen(archive)

    def test_two_partitions(self):
        with (DOCS / "s2-medium-remaining.csv").open(encoding="utf8") as f:
            rows = list(csv.DictReader(f))
        schedule = {(int(r["round"]), int(r["index"])): dict(order=[r["first"], r["second"]]) for r in rows}
        self.assertEqual(len(rows), 72)
        self.assertEqual(len(schedule), 72)
        budget = read(DOCS / "s2-medium-schedule.json")
        for key, column, limit in (("fourHours", "offset4h", 14400), ("eightHours", "offset8h", 28800)):
            batches = budget[key]
            lookup = assignments(schedule, batches, limit)
            for r in rows:
                self.assertEqual(lookup[int(r["round"]), int(r["index"])], int(r[column]))
            for invalid in (batches[1:], batches + batches[:1], [dict(batches[0], budgetSeconds=limit+1)] + batches[1:]):
                with self.assertRaises(ValueError):
                    assignments(schedule, invalid, limit)
