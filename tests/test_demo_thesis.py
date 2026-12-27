from contextlib import redirect_stdout
from io import StringIO
import unittest
from unittest.mock import patch

from scripts.demo_thesis import ROOT, grants, read, selection, totals, s2_totals


class DemoTests(unittest.TestCase):
    def test_defense(self):
        from scripts.demo_thesis import defense
        output = StringIO()
        with redirect_stdout(output):
            defense()
        for value in ("8480", "12/90", "80.98%", "96.58%", "Gemini: 4/4", "Qwen2.5-Coder: 0/4"):
            self.assertIn(value, output.getvalue())

    def test_reject_inconsistent_large_rows(self):
        from scripts.demo_thesis import DOCS, large_results
        for key, value in (("index", -1), ("selectedDrift", {"bad": "match"})):
            data = read(DOCS / "large-progress.json")
            data["strata"][0]["matched"]["rows"][0][key] = value
            with redirect_stdout(StringIO()), self.assertRaises(ValueError):
                large_results(data)

    def test_confirmed_demo(self):
        from scripts.demo_thesis import final_results
        output = StringIO()
        with redirect_stdout(output):
            final_results()
        for value in ("180", "7470 -> 360", "42570 -> 2160", "95.18%", "94.93%", "2/48"):
            self.assertIn(value, output.getvalue())
        self.assertEqual(output.getvalue().count("80/80"), 2)

    def test_protocol_demo_rejects_wrong_observation(self):
        from scripts.demo_thesis import protocol_example
        values = [{}, {"runId": "other"}, {}, read(ROOT / "docs/experiments/rq3-rule-replay.json")]
        with patch("scripts.demo_thesis.read", side_effect=values), self.assertRaisesRegex(
                ValueError, "Unexpected measured input"):
            protocol_example(ROOT)

    def test_policy_display_keeps_individual_rules(self):
        p = read(ROOT / "examples/runtime/model-proposals/blocked/proposal.json")
        self.assertEqual(grants(p["before"]), "[control] -> api:8080/TCP")
        self.assertEqual(grants(p["after"]), "[frontend, control] -> api:8080/TCP")
        p["after"]["spec"]["ingress"][0]["from"][0]["namespaceSelector"] = {}
        with self.assertRaises(ValueError):
            grants(p["after"])

    def test_demo_distinguishes_plans_from_measurements(self):
        out = StringIO()
        with redirect_stdout(out):
            selection()
            totals()
            s2_totals()
        for expected in ("47/48", "18/18, 18/18, 18/18, 18/18, 18/18", "83.56%", "85.42%",
                         "9/9", "4/9", "23.71%", "31.73%", "80.57%", "80.70%", "80.86%", "80.59%", "80.35%", "90 cặp từ 18 ca", "828 lượt chưa thử", "4/48 quan hệ", "36 lượt", "1494 -> 72", "16 ca", "2 ca đối chứng"):
            self.assertIn(expected, out.getvalue())

    def test_ec2_example_uses_one_pinned_pair(self):
        from scripts.demo_thesis import demo_pair, ec2_case
        from unittest.mock import patch
        row = demo_pair()
        self.assertEqual((row["block"], row["index"]), ("rq-scale-small-20261212-01", "0"))
        self.assertEqual((row["full_attempts"], row["change_attempts"]), ("83", "56"))
        with patch("scripts.demo_thesis.read", return_value={"apps": {}}):
            with self.assertRaisesRegex(ValueError, "replay data changed"):
                ec2_case(None)

    def test_static_disagreement_is_visible(self):
        from unittest.mock import patch

        def altered(path):
            data = read(path)
            if path.name == "npguard-comparison.json":
                data[0]["static"] = {}
            return data

        out = StringIO()
        with patch("scripts.demo_thesis.read", side_effect=altered), redirect_stdout(out):
            s2_totals()
        self.assertIn("17/18, 17/18, 17/18, 17/18, 17/18", out.getvalue())

    def test_medium_summary(self):
        from scripts.demo_thesis import medium_totals
        out = StringIO()
        with redirect_stdout(out):
            medium_totals()
        for expected in ("80,20%", "93,85%", "89,19%", "89,15%", "12 lượt thiếu quyền", "4 lượt thừa quyền", "Cả hai ca đối chứng",
                         "897,9 → 177,6", "136,2 giây", "42 lần thử chính mất 51,0", "71,3 giây"):
            self.assertIn(expected, out.getvalue())
