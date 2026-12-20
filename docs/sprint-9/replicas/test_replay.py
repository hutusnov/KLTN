import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from scripts.prepare_multinode_fixture import prepare, documents
from replay import select, archive, read, subset, RUNS


class ReplicaTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read(Path(__file__).with_name("scope.json"))

    def test_evidence(self):
        self.assertEqual(set(self.data), set(RUNS))
        ids = []
        for key, row in self.data.items():
            self.assertEqual(row["sha256"], RUNS[key][1])
            self.assertEqual((row["mainAttempts"],row["controls"]), (30,150))
            for name, s in row["stages"].items():
                ids.append(s["runId"])
                if name not in ("blocked","open"):
                    self.assertEqual(s["full"], {})
                    self.assertNotIn("offlinePlans", s)
        self.assertEqual(len(set(ids)), 15)

    def test_scope(self):
        for row in self.data.values():
            for name in ("blocked","open"):
                stage = row["stages"][name]
                plans = stage["offlinePlans"]
                asymmetric = row["layout"] == "one-api"
                self.assertEqual(len(plans["template"]["selected"]), 0 if asymmetric else 3)
                self.assertEqual(len(plans["both"]["selected"]), 3)
                self.assertEqual(plans["noAPI"]["fallback"], "missing-live-workload")
                self.assertEqual(stage["byReplica"]["B"],stage["full"])
                self.assertEqual(stage["byReplica"]["A"],{} if asymmetric else stage["full"])
                self.assertEqual(plans["A"]["outsideSelection"], sorted(stage["full"]) if asymmetric else [])
                self.assertEqual(plans["B"]["outsideSelection"], [])

    def test_rebuild_plans_without_artifacts(self):
        for row in self.data.values():
            with TemporaryDirectory() as td:
                root=Path(td)/"fixture"
                prepare(root,*row["workers"],spread_api=True,one_api=row["layout"]=="one-api")
                folder=root/row["layout"]
                tam,=documents(folder,"tam.yaml")
                for name in ("blocked","open"):
                    stage=row["stages"][name]
                    plans=select(folder,name,tam,stage["plannerInput"],row["workers"],stage["full"])
                    self.assertEqual(plans,stage["offlinePlans"])

    def test_guard(self):
        guards = [s["measuredGuard"] for row in self.data.values()
                  for s in row["stages"].values() if "measuredGuard" in s]
        self.assertEqual(len(guards),2)
        for g in guards:
            self.assertEqual((g["exitCode"],g["selected"],len(g["missing"])), (3,[],3))

    def test_bad_hash(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"bad.zip"
            p.write_bytes(b"broken")
            with self.assertRaisesRegex(ValueError,"artifact hash"):
                archive(p,"50630682402")

    def test_missing_pod(self):
        with self.assertRaisesRegex(ValueError,"incomplete inventory"):
            subset({"workloads":[{"id":"api"}]}, {"api":[{"node":"A"}]}, "A")


if __name__=="__main__":
    unittest.main()
