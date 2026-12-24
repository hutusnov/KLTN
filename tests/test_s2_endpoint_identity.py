import unittest
from copy import deepcopy

from scripts.s2_endpoint_identity import endpoints


class PairedEndpointTests(unittest.TestCase):
    def setUp(self):
        rows = [dict(podUID=k, revision=5, endpointId=i, identity=100+i)
                for i, k in enumerate(["app", "control", "probe"], 1)]
        nodes = [dict(node="node", agentUID="agent", repositoryRevision=5, endpoints=rows)]
        self.e = dict(status="complete", inventoryStable=True, barrierBefore=nodes, barrierAfter=deepcopy(nodes),
                      originalInventory={"a": [dict(uid="app", node="node")]},
                      controlInventory=[dict(uid="control", node="node")])

    def test_persistent_endpoints_only(self):
        first = endpoints(self.e)
        self.assertEqual(set(first), {"app", "control"})
        for key in ("barrierBefore", "barrierAfter"):
            self.e[key][0]["endpoints"][2]["podUID"] = "new-probe"
        self.assertEqual(first, endpoints(self.e))
        for key in ("barrierBefore", "barrierAfter"):
            self.e[key][0]["endpoints"][0]["identity"] += 1
        self.assertNotEqual(first, endpoints(self.e))

    def test_incomplete_or_stale_evidence(self):
        for field, value in [("podUID", "other"), ("identity", None), ("revision", 4), ("podUID", "app")]:
            e = deepcopy(self.e)
            for key in ("barrierBefore", "barrierAfter"):
                e[key][0]["endpoints"][1][field] = value
            with self.assertRaises(ValueError):
                endpoints(e)

    def test_changed_agent_within_run(self):
        self.e["barrierAfter"][0]["agentUID"] = "new"
        with self.assertRaises(ValueError):
            endpoints(self.e)

    def test_archive_bound_to_case_and_digest(self):
        import hashlib
        import io
        from pathlib import Path
        import tarfile
        from tempfile import TemporaryDirectory
        from scripts.s2_endpoint_identity import archived

        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            name = "archives/case00/data.tar.xz"
            path = folder / name
            path.parent.mkdir(parents=True)
            with tarfile.open(path, "w:xz") as tar:
                info = tarfile.TarInfo("out/case00/order.json")
                info.size = 2
                tar.addfile(info, io.BytesIO(b"{}"))
            with self.assertRaises(ValueError):
                archived(folder, "case00", {name: "0"*64})
            load = archived(folder, "case00", {name: hashlib.sha256(path.read_bytes()).hexdigest()})
            self.assertEqual(load(folder / "out/case00/order.json"), {})
            with self.assertRaises(KeyError):
                load(folder / "out/case01/order.json")
