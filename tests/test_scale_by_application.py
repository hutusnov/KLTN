import unittest
from scripts.scale_by_application import group, read, report


class ScaleByApplicationTests(unittest.TestCase):
    def test_totals(self):
        data = report()
        for scale, full, s1, s2 in [("small", 7470, 3735, 360), ("medium", 42570, 21285, 2160)]:
            rows = data[scale].values()
            self.assertEqual([sum(r[k] for r in rows) for k in
                              ("fullAttempts", "s1FullAttempts", "s1Attempts", "s2Attempts", "hits", "reference")],
                             [full, full, s1, s2, 80, 80])

    def test_duplicate_or_wrong_case(self):
        a = [r for r in read("ec2-180/pairs.csv") if r["profile"] == "medium" and r["application"] == "teastore"]
        b = [r for r in read("s2-medium-final/pairs.csv") if r["case"].startswith("teastore/")]
        for changed in [b[:-1]+b[:1], b[:-1]+[dict(b[-1], case="teastore/unknown")]]:
            with self.assertRaises(ValueError):
                group(a, changed)
