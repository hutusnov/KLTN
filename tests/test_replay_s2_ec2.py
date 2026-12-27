import csv
import unittest

from scripts.audit_scale_oam import CHECKS
from scripts.replay_s2_ec2 import ROOT, project


class ReplayTests(unittest.TestCase):
    def setUp(self):
        src, dst = {"uid": "a"}, {"uid": "b"}
        self.tam = {"relations": [dict(id="r1", source="x", destination="y",
                                       expected="deny", protocol="TCP", port=80)]}
        self.ev = dict(status="complete", sourceInventory={"x": [src]}, originalInventory={"y": [dst]})
        self.oam = dict(strategy="full-matrix",
                        plan=[dict(id="p", relationId="r1", source=src, destination=dst, port=80, protocol="TCP")],
                        attempts=[dict(probeId="p", number=1, checks=dict.fromkeys(CHECKS, True),
                                       outcome="connected", reason="connected")])

    def test_omitted_drift_stays_visible(self):
        kept, drift, n = project(self.tam, {"selectedRelations": []}, self.oam, self.ev, "demo")
        self.assertEqual((kept, drift, n), ({}, {"demo/r1": "over-permission"}, 1))
        self.assertEqual(drift.keys() - kept.keys(), {"demo/r1"})

    def test_missing_controls_rejected(self):
        self.oam["attempts"][0]["checks"]["controlsHealthy"] = False
        with self.assertRaises(ValueError):
            project(self.tam, {"selectedRelations": []}, self.oam, self.ev, "demo")

    def test_export_matches_pair_keys(self):
        def read_csv(path):
            with path.open(encoding="utf8") as f:
                return list(csv.DictReader(f))
        original = read_csv(ROOT / "pairs.csv")
        rows = read_csv(ROOT.parent / "rq2-replay.csv")
        self.assertEqual(len(rows), 180)
        for r, ref in zip(rows, original, strict=True):
            for k in ("block", "round", "profile", "application", "case"):
                self.assertEqual(r[k], ref[k])
            self.assertEqual(r["archive"], "case%02d" % int(ref["index"]))
            self.assertEqual(r["runtimeS2"], "False")
            self.assertEqual(r["fullAttempts"], ref["full_attempts"])
            drift = {s.split("=")[0] for s in r["observed"].split()}
            self.assertEqual(set(r["missed"].split()), drift - set(r["selected"].split()))
            self.assertEqual(len(drift), int(ref["full_over"]) + int(ref["full_under"]))
