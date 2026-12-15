"""Check published EKS summaries offline, without claiming a new runtime run."""

import csv
import hashlib
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EKS = ROOT / "docs/eks"
RUN = "e1-20261214144050"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


class EksEvidence(unittest.TestCase):
    def test_frozen_summaries(self):
        with (EKS / "cases.csv").open(encoding="utf-8-sig") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 6)
        for app, job, size in (
            ("teastore", "teastore-5", 21),
            ("online-boutique", "online-boutique-1", 27),
        ):
            with self.subTest(app=app):
                report = read(EKS / "runs" / f"{RUN}-{job}.json")
                self.assertTrue(report["diagnosticOnly"])
                self.assertEqual((report["application"], report["run"]), (app, job))
                bundle = ROOT / "benchmarks/applications" / app / "generated"
                self.assertEqual(
                    report["commit"], read(bundle / "profile.json")["sourceCommit"]
                )
                self.assertEqual(len(report["inputs"]), 10)
                for path, digest in report["inputs"].items():
                    data = (bundle / Path(path).name).read_bytes()
                    self.assertEqual(hashlib.sha256(data).hexdigest(), digest, path)
                cases = {c["id"]: c for c in read(bundle / "cases.json")}
                self.assertCountEqual(
                    [r["case"] for r in rows if r["application"] == app], list(cases)
                )
                self.assertCountEqual([c["case"] for c in report["cases"]], list(cases))
                matrices = list(report["baselines"])
                self.assertEqual(len(matrices), 3)
                self.assertFalse(any(m["drift"] for m in matrices))
                for run in report["cases"]:
                    case = cases[run["case"]]
                    self.assertEqual(run["operator"], case["operator"])
                    labels = case["expected"]["labels"]
                    self.assertEqual(len(labels), size)
                    expected = {k: v for k, v in labels.items() if v != "match"}
                    self.assertEqual(run["mutation"]["drift"], expected)
                    for key in ("baselineBefore", "baselineAfter"):
                        self.assertEqual(run[key]["drift"], {})
                    matrices.extend(
                        run[k] for k in ("baselineBefore", "mutation", "baselineAfter")
                    )
                self.assertEqual(len({m["artifact"] for m in matrices}), 12)
                for m in matrices:
                    self.assertEqual((m["main"], m["controls"]), (size, 5 * size))
                    self.assertTrue(0 < m["probeSeconds"] <= m["totalSeconds"])

    def test_recorded_teardown(self):
        inventory = read(EKS / "runs" / f"{RUN}-cleanup.json")
        self.assertIs(inventory["clusterPresent"], False)
        self.assertEqual(inventory["node"], "terminated")
        for resource in ("vpc", "eni", "nat", "ebs", "logGroups"):
            self.assertEqual(inventory[resource], 0)
        for stack in ("cluster", "nodegroup-viet-lab"):
            self.assertEqual(
                inventory[f"eksctl-kltn-eks-viet-{RUN}-{stack}"], "DELETE_COMPLETE"
            )
