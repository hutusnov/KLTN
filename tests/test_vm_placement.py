from copy import deepcopy
import unittest
from scripts.multinode_apps import other
from scripts.run_ticket_slice import steps


class PlacementAppTests(unittest.TestCase):
    def test_cross_case_moves_only_the_target(self):
        hosts = ["local", "remote", "third"]
        for app, target, rid, total in (
            ("teastore", "teastore-auth", "r010", 21),
            ("online-boutique", "adservice", "r008", 27),
        ):
            same, cross = [other(app, hosts, flag) for flag in (False, True)]
            for files in (same, cross):
                self.assertEqual(len(list(steps(files))), 5)
                self.assertEqual(len(files["tam"]["relations"]), total)
                self.assertIn(rid, files["plan"]["selected"])
                self.assertEqual(files["static_labels"][rid], "under-permission")
            for key in ("tam", "controls", "plan", "static_labels"):
                self.assertEqual(same[key], cross[key])
            for stage in ("opened", "before", "after"):
                for a, b in zip(same[stage]["items"], cross[stage]["items"], strict=True):
                    if a["kind"] == "Deployment" and a["metadata"]["name"] == target:
                        self.assertEqual(
                            b["spec"]["template"]["spec"]["nodeSelector"]["kubernetes.io/hostname"],
                            "remote",
                        )
                        b = deepcopy(b)
                        b["spec"]["template"]["spec"]["nodeSelector"]["kubernetes.io/hostname"] = "local"
                    self.assertEqual(a, b)

    def test_final_snapshot_rejects_drift_or_misplaced_pod(self):
        from pathlib import Path
        from unittest.mock import patch
        from scripts.replay_vm_series import check_final

        policy = dict(kind="NetworkPolicy", metadata=dict(name="allow"), spec={"ingress": []})
        deployment = dict(
            kind="Deployment",
            spec=dict(
                replicas=1,
                selector=dict(matchLabels={"app": "service"}),
                template=dict(spec=dict(nodeSelector={"kubernetes.io/hostname": "worker"})),
            ),
        )
        pod = dict(
            metadata=dict(uid="pod", labels={"app": "service"}),
            spec=dict(nodeName="node-a"),
            status=dict(phase="Running", containerStatuses=[dict(ready=True, restartCount=0)]),
        )
        live = deepcopy(policy)
        data = {
            "before.json": [policy, deployment],
            "final-policies.json": [live],
            "final-pods.json": [pod],
        }
        workers = [dict(hostname="worker", node="node-a")]
        with patch("scripts.replay_vm_series.read", side_effect=lambda p: {"items": data[p.name]}):
            self.assertEqual(check_final(Path("."), workers), 1)
            live["spec"]["ingress"].append({})
            with self.assertRaisesRegex(ValueError, "Restored policies"):
                check_final(Path("."), workers)
            live["spec"]["ingress"].clear()
            pod["spec"]["nodeName"] = "node-b"
            with self.assertRaisesRegex(ValueError, "Final placement"):
                check_final(Path("."), workers)
