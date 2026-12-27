import csv
import hashlib
import unittest

from scripts.compare_boutique_environments import (
    APP, CASES, EC2, E1, FILES, LOCAL, ROOT, inputs, observe, read, summary_sha256,
)


class EnvironmentComparisonTests(unittest.TestCase):
    def test_summary_only_normalizes_crlf(self):
        lf = E1.read_bytes().replace(b"\r\n", b"\n")
        expected = hashlib.sha256(lf).hexdigest()
        self.assertEqual(summary_sha256(lf.replace(b"\n", b"\r\n")), expected)
        self.assertNotEqual(summary_sha256(lf.rstrip()), expected)
        self.assertNotEqual(summary_sha256(lf.replace(b"online-boutique", b"other")), expected)

    def test_comparison_matches_sources(self):
        report = read(ROOT / "docs/experiments/boutique-environments.json")
        self.assertFalse(report["eksArchiveReplayed"])
        self.assertTrue(report["diagnosticOnly"])
        self.assertEqual(report["eksSummarySha256"], summary_sha256(E1.read_bytes()))
        eks, _, cases = inputs()
        self.assertEqual({x["case"] for x in report["cases"]}, CASES)
        with (EC2 / "pairs.csv").open(encoding="utf8") as f:
            ids = {(r["case"], int(r["round"])): (r["block"], "case%02d" % int(r["index"]))
                   for r in csv.DictReader(f) if r["application"] == APP and r["profile"] == "small"}
        for case in report["cases"]:
            key = case["case"]
            ref = next(c for c in eks["cases"] if c["case"] == key)
            self.assertEqual(case["afterSha256"], cases[key]["afterSha256"])
            self.assertEqual(case["eksSummary"], [ref[k]["drift"] for k in
                             ("baselineBefore","mutation","baselineAfter")])
            self.assertTrue(case["localMatchesSummary"])
            self.assertEqual(case["localWindows"], case["eksSummary"])
            self.assertEqual([r["round"] for r in case["ec2Small"]], [1,2,3,4,5])
            for r in case["ec2Small"]:
                self.assertTrue(r["matchesSummary"])
                self.assertEqual(ids[key, r["round"]], (r["block"], r["caseFolder"]))
                self.assertEqual(report["ec2BlockBaselines"][r["block"]], [{}, {}, {}])
                self.assertEqual([{}, r["during"], r["restored"]], case["eksSummary"])

    def test_wrong_namespace_and_unrelated_policy(self):
        data = {k: read(LOCAL / "raw/peer-mismatch/before" / (k + ".json")) for k in FILES}
        expected = [x for k in ("baseline","control-policies")
                    for x in read(LOCAL / "inputs" / (k+".json"))["items"]]
        self.assertEqual(observe(data, data["tam"], expected), {})
        with self.assertRaises(ValueError):
            observe(data, data["tam"], expected[1:])
        data["oam"]["plan"][0]["source"]["namespace"] = "another"
        with self.assertRaises(ValueError):
            observe(data, data["tam"], expected)
