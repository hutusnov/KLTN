import csv
import json
import tempfile
import unittest
from pathlib import Path

from scripts.summarize_s2 import FULL, S2, published_row, verify_round


class PublicationTests(unittest.TestCase):
    def test_reject_changed_measurements_or_summary(self):
        pairs = [dict(index=i, key=f"app/{i}", app="app", round=2, order=[FULL, S2],
                      attempts={FULL: 8, S2: 2}, strategyWallSeconds={FULL: 20, S2: 10},
                      timeReductionPct=50, probeWindowSeconds={FULL: {"app": 9}, S2: {"app": 2}},
                      referenceDrift={}, selectedDrift={}, untested=["r1"]) for i in range(18)]
        result = dict(pairs=pairs, missing=[{}], scheduleComplete=False)
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            summary = folder / "summary.json"
            summary.write_text(json.dumps(dict(round=2, remaining=1, scheduleComplete=False)))
            rows = list(map(published_row, pairs))

            def write_rows():
                with (folder / "pairs.csv").open("w", newline="") as f:
                    writer = csv.DictWriter(f, fieldnames=list(rows[0]))
                    writer.writeheader()
                    writer.writerows(rows)

            write_rows()
            self.assertEqual(len(verify_round(result, folder)), 18)
            for field in rows[0]:
                with self.subTest(field=field):
                    rows[-1][field] = "altered"
                    write_rows()
                    with self.assertRaisesRegex(ValueError, field):
                        verify_round(result, folder)
                    rows[-1] = published_row(pairs[-1])
            write_rows()
            summary.write_text("{}")
            with self.assertRaisesRegex(ValueError, "summary mismatch"):
                verify_round(result, folder)
