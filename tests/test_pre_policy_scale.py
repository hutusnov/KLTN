import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.pre_policy_scale import assess, prepare_open, read, run


class PrePolicyScaleTests(unittest.TestCase):
    def test_offline_exports_only_sentinel_and_preserves_intent(self):
        for profile, paths in (("small", (60, 23)), ("medium", (412, 61))):
            with self.subTest(profile=profile), tempfile.TemporaryDirectory() as tmp:
                plan = prepare_open(profile)
                out = Path(tmp) / "plan"
                with patch("scripts.pre_policy_scale.Block") as block:
                    run(plan, out)
                    block.assert_not_called()
                self.assertFalse(read(out / "plan.json")["runtimeExecuted"])
                self.assertFalse((out / "pre-policy.json").exists())
                policies = [x for x in plan["before"] if x["kind"] == "NetworkPolicy"]
                self.assertEqual([p["metadata"]["name"] for p in policies], ["npg-sentinel-ingress"] * 2)
                self.assertEqual(tuple(sum(v["paths"][k] for v in plan["counts"].values())
                                       for k in ("allow", "deny")), paths)
                for app in plan["inputs"]:
                    tam = read(out / "inputs" / app / "tam.json")
                    self.assertEqual(tam, plan["inputs"][app]["tam"])
                with self.assertRaises(FileExistsError):
                    run(plan, out)

    def test_reject_wrong_controls(self):
        from scripts.pre_policy_scale import load
        def bad(*args):
            manifest, tam, controls = load(*args)
            controls["ports"]["TCP"]["deny"] = 8090
            return manifest, tam, controls
        with patch("scripts.pre_policy_scale.load", bad), self.assertRaisesRegex(ValueError, "sentinel"):
            prepare_open("small")

    def test_all_paths_must_connect_including_future_denies(self):
        plan = prepare_open("small")
        tam = plan["inputs"]["teastore"]["tam"]
        counts = plan["counts"]["teastore"]
        inventory = {name: list(range(n)) for name, n in counts["replicas"].items()}
        labels = {r["id"]: "match" if r["expected"] == "allow" else "over-permission" for r in tam["relations"]}
        assess(tam, counts, labels, 56, inventory)
        for bad, n, pods in ((dict(labels, r015="match"), 56, inventory),
                             (dict(labels, r010="under-permission"), 56, inventory),
                             (labels, 55, inventory), (labels, 56, {})):
            with self.assertRaises(ValueError):
                assess(tam, counts, bad, n, pods)

    def test_namespace_preflight_failure_stops_before_probes(self):
        with tempfile.TemporaryDirectory() as tmp, patch("scripts.pre_policy_scale.Block") as block:
            out = Path(tmp) / "trial"
            block.return_value.preflight.side_effect = ValueError("Unmanaged namespace")
            with patch("scripts.pre_policy_scale.subprocess.check_output", return_value="fixture"), self.assertRaisesRegex(ValueError, "Unmanaged"):
                run(prepare_open("small"), out, "kind-test", Path(tmp))
            block.return_value.run_strategy.assert_not_called()
            self.assertFalse((out / "pre-policy.json").exists())

    def test_deployment_time_and_incomplete_rollout(self):
        from scripts.pre_policy_scale import deploy_fresh
        from types import SimpleNamespace
        from copy import deepcopy

        for mode in ("success", "occupied", "partial", "replaced", "timeout"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as tmp:
                plan = prepare_open("small")
                created = []
                def kube(action, kind, *args, body=None):
                    if action == "create":
                        obj = deepcopy(body)
                        obj["metadata"].update(uid=str(len(created)), generation=2)
                        created.append(obj)
                        return obj
                    if kind == "nodes":
                        return {"items": [{}]}
                    if kind == "daemonset":
                        return {}
                    if kind == "networkpolicy":
                        return {"items": [d["sentinel"] for d in plan["inputs"].values()]}
                    if kind == "namespace":
                        return {"metadata": {"labels": {"netpolguard-lab": "rq-single"}, "uid": args[0]}}
                    if kind == "deploy":
                        rows = [o for o in created if o["kind"] == "Deployment"
                                and o["metadata"]["namespace"] == args[1]]
                        for obj in rows:
                            count = obj["spec"].get("replicas", 1)
                            obj["status"] = dict(replicas=count, updatedReplicas=count, readyReplicas=count,
                                                 availableReplicas=count, observedGeneration=2)
                        if mode == "partial":
                            rows[0]["status"]["readyReplicas"] = 0
                        if mode == "replaced":
                            rows[0]["metadata"]["uid"] = "different"
                        return {"items": rows}
                    return {"items": [{"kind": "Pod"}] if mode == "occupied" and "online-boutique" in args[1] else []}

                block = SimpleNamespace(dest=Path(tmp), plan=plan, kube=kube)
                path = block.dest / "deployment.json"
                with patch("scripts.pre_policy_scale.time.sleep") as sleep:
                    sleep.side_effect = TimeoutError
                    if mode == "success":
                        deploy_fresh(block)
                        data = read(path)
                        self.assertTrue(data["complete"])
                        self.assertEqual(sum(len(v) for v in data["deployments"].values()), 25)
                        self.assertLessEqual(data["createSeconds"], data["deploymentSeconds"])
                        self.assertEqual(len(data["observedReadySeconds"]), 2)
                    else:
                        with self.assertRaises((ValueError, TimeoutError)):
                            deploy_fresh(block, timeout=0 if mode == "timeout" else 600)
                        if mode == "occupied":
                            self.assertEqual(created, [])
                            self.assertFalse(path.exists())
                        else:
                            self.assertFalse(read(path)["complete"])
                            self.assertNotIn("deploymentSeconds", read(path))

    def test_no_deployment_without_context(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "explicit lab"):
                run(prepare_open("small"), Path(tmp) / "out", fresh=True)
