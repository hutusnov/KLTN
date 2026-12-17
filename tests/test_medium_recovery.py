import unittest
from copy import deepcopy

from scripts.check_medium_recovery import MARKER, NS, PREFIX, inspect_pods, pod_manifest


class OwnershipTests(unittest.TestCase):
    def setUp(self):
        src = dict(uid="a", name="auth", namespace=NS, node="node", labels={"app": "auth"})
        self.sources = {"a": src}
        self.pod = pod_manifest(src, {"spec": {}}, PREFIX[4:-1] + "0" * 20, PREFIX + "0")
        self.pod["metadata"].update(uid="b", resourceVersion="4")

    def test_ignore_helpers(self):
        pods = [self.pod, {"metadata": {"name": "npg-outsider-abc"}}]
        result = inspect_pods(pods, self.sources)
        self.assertEqual([p["uid"] for p in result["verifiedPods"]], ["b"])
        self.assertEqual(len(result["absentFromSnapshot"]), 31)

    def test_reject_unsafe_snapshots(self):
        for field in ("marker", "owner", "container", "namespace", "duplicate"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                pod = deepcopy(self.pod)
                m = pod["metadata"]
                if field == "marker":
                    del m["annotations"][MARKER]
                elif field == "owner":
                    m["ownerReferences"][0]["uid"] = "unknown"
                elif field == "container":
                    pod["spec"]["containers"][0]["image"] = "other"
                elif field == "namespace":
                    m["namespace"] = "other"
                inspect_pods([pod, pod] if field == "duplicate" else [pod], self.sources)
