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
