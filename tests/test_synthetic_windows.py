import csv
import unittest

from scripts.synthetic_windows import DOCS, durations, grouped


class SyntheticWindows(unittest.TestCase):
    def test_published_groups_exclude_empty_selection(self):
        with (DOCS / "synthetic-windows.csv").open(encoding="utf8") as f:
            rows = [{k: float(v) for k, v in row.items() if k not in ("layout", "case") and v}
                    for row in csv.DictReader(f)]
        self.assertEqual(len(rows), 20)
        self.assertEqual(sum("s2_window" not in r for r in rows), 2)
        groups = list(grouped(rows))
        self.assertEqual(sum(n for _, n, _, _ in groups), 18)
        count, n, cli, window = groups[-1]
        self.assertEqual((count, n), (9, 4))
        self.assertAlmostEqual(cli, 38.49, places=2)
        self.assertAlmostEqual(window, 0.70, places=2)

    def test_stage_outside_elapsed_rejected(self):
        for value in (0, -1, 12, float("nan")):
            with self.assertRaises(ValueError):
                durations({"stageSeconds": dict(workloadReadiness=2, probeReadinessAndPolicy=3,
                                                probeWindow=value)}, 15)
