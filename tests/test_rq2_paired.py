import csv
import unittest

from scripts.rq2_extended_pilot import ROOT, generate


def rows(name):
    with (ROOT.parent / "docs/experiments" / name).open(encoding="utf8") as f:
        return list(csv.DictReader(f))


class PairedTests(unittest.TestCase):
    def test_two_targets_against_separate_plans(self):
        singles = {(r["profile"], r["target"], r["mutation"]): r for r in rows("rq2-pilot.csv")}
        pairs = rows("rq2-paired.csv")
        for profile in ("small", "medium"):
            group = [r for r in pairs if r["profile"] == profile]
            self.assertEqual(len(group), 240)
            self.assertEqual(len({r["afterSha256"] for r in group}), 240)
            self.assertEqual(len({r["target"] for r in group}), 240)
            for r in group:
                a, b = r["target"].split("+")
                self.assertNotEqual(a, b)
                first = singles[profile, a, "missing-rule"]
                second = singles[profile, b, "extra-peer"]
                for key in ("selected", "modeledDrift"):
                    self.assertEqual(set(r[key].split()), set(first[key].split()) | set(second[key].split()))
                self.assertEqual(r["omitted"], "")
                self.assertEqual(r["runtimeExecuted"], "False")
                self.assertEqual(int(r["relation"]), int(first["relation"]) + int(second["relation"]))
            sample = next(generate(profile, paired=True))
            self.assertEqual({k: str(v) for k, v in sample.items()}, group[0])
