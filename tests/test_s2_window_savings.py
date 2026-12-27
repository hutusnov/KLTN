import unittest

from scripts.s2_window_savings import load, summarize


class WindowSavings(unittest.TestCase):
    def test_replay(self):
        tea, shop = summarize(load())
        self.assertAlmostEqual(tea["medianControlsPct"], 84.4657, places=4)
        self.assertAlmostEqual(shop["medianControlsPct"], 77.5174, places=4)
        for group in (tea, shop):
            for row in group["pairs"]:
                self.assertAlmostEqual(row["secondsSaved"], sum(
                    row[k] for k in ("mainSaved", "controlsSaved", "residualSaved")))

    def test_difference_before_division(self):
        rows = load()
        rows[0].update(full_windowSeconds=100, full_primarySeconds=30, full_controlsSeconds=60,
                       s2_windowSeconds=50, s2_primarySeconds=5, s2_controlsSeconds=40)
        pair = next(summarize(rows))["pairs"][0]
        self.assertEqual(pair["controlsPct"], 40)
        self.assertEqual(pair["residualSaved"], 5)

    def test_reject_bad_evidence(self):
        for change in (dict(block=2), dict(sameDrifts="False"), dict(full_primarySeconds="nan"),
                       dict(full_windowSeconds=1), dict(s2_windowSeconds=10000)):
            rows = load()
            rows[0].update(change)
            with self.assertRaises(ValueError):
                list(summarize(rows))
        with self.assertRaises(ValueError):
            list(summarize(load()[:-1]))
