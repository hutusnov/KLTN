import unittest
from pathlib import Path

from scripts.prepare_s2 import prepare_sizes, prepare, read
from scripts.s2_large_plan import LARGE, summarize


class LargePlan(unittest.TestCase):

    def test_large_replay_checks_capacity_and_schedule(self):
        from tempfile import TemporaryDirectory
        from scripts.run_s2_block import block_plan
        from scripts.prepare_s2 import export, save
        from scripts.summarize_s2 import validate_large_block
        plan = block_plan("large")
        node = {"metadata": {"name": "lab"}, "status": {"allocatable": {"pods": "209"}}}
        row = dict(passed=True, eligible=True, occupiedPods=130, probePods=79,
                   podShortfall=0, cpuShortfallMilli=0, memoryShortfallMi=0)
        with TemporaryDirectory() as temp:
            root = Path(temp) / "block"
            export(plan, root)
            path = root / "preflight-probe-placement.json"
            save(path, dict(passed=True, probePods=79, nodes={"lab": row}))
            validate_large_block(plan, root, node)
            for field, value in (("probePods", 78), ("occupiedPods", 131), ("occupiedPods", 119),
                                 ("cpuShortfallMilli", 1), ("memoryShortfallMi", 1), ("eligible", False)):
                with self.subTest(field=field, value=value):
                    path.unlink()
                    save(path, dict(passed=True, probePods=79, nodes={"lab": dict(row, **{field: value})}))
                    with self.assertRaisesRegex(ValueError, "Large capacity"):
                        validate_large_block(plan, root, node)
            schedule = root / "schedule.json"
            wrong = read(schedule)
            wrong["profile"] = "medium"
            schedule.unlink()
            save(schedule, wrong)
            with self.assertRaisesRegex(ValueError, "Large schedule"):
                validate_large_block(plan, root, node)

    def test_large(self):
        plan = prepare_sizes("large", LARGE, "medium")
        result = summarize(plan)
        expected = Path(__file__).resolve().parents[1] / "docs/experiments/s2-large-plan.json"
        self.assertEqual(result, read(expected))
        self.assertFalse(result["runtimeExecuted"])
        self.assertEqual(len(plan["schedule"]), 90)
        self.assertEqual(result["fullPeakExcludingSystem"], 199)
        self.assertEqual(result["fullPrimaryPerRound"], 18 * (1091 + 357))
        self.assertEqual(result["selectedPrimaryPerRound"], 9 * (132 + 12))
        medium = prepare("medium")
        self.assertEqual(medium["schedule"], plan["schedule"])
        for key, case in plan["cases"].items():
            self.assertEqual(case["selected"], medium["cases"][key]["selected"])
            self.assertTrue(result["s2ByCase"][key]["withinProbeLimits"])
        case["plannedAttempts"]["full-matrix"] += 1
        with self.assertRaisesRegex(ValueError, "budgets differ"):
            summarize(plan)

    def test_shared_capacity(self):
        from scripts.run_s2_block import block_plan
        from netpolguard.experiments.runner import concurrent_probe_placement
        plan = block_plan("large")
        apps, pods = [], {"items": []}
        for data in plan["inputs"].values():
            resources = data["app"]["items"]
            apps.append((resources, data["tam"], data["controls"]))
            for d in resources:
                if d["kind"] != "Deployment":
                    continue
                template = d["spec"]["template"]
                for _ in range(d["spec"].get("replicas", 1)):
                    pods["items"].append({
                        "metadata": dict(template["metadata"], namespace=d["metadata"]["namespace"],
                                         uid=str(len(pods["items"]))),
                        "spec": dict(template["spec"], nodeName="lab")})
        limits = dict(pods="199", cpu="10345m", memory="21432Mi")
        nodes = {"items": [{"metadata": {"name": "lab"}, "status": {
            "conditions": [{"type": "Ready", "status": "True"}], "allocatable": limits}}]}
        def assess(group):
            return concurrent_probe_placement(nodes, pods, group)
        result = assess(apps)
        self.assertTrue(result["passed"], result)
        self.assertEqual(result["probePods"], 79)
        for key, value, field in [("pods", "198", "podShortfall"), ("cpu", "10344m", "cpuShortfallMilli"),
                                  ("memory", "21431Mi", "memoryShortfallMi")]:
            original, limits[key] = limits[key], value
            self.assertTrue(all(assess([app])["passed"] for app in apps))
            result = assess(apps)
            self.assertFalse(result["passed"], key)
            self.assertEqual(result["nodes"]["lab"][field], 1)
            limits[key] = original
        pods["items"].append({"metadata": {"namespace": "kube-system", "uid": "system"},
                              "spec": {"nodeName": "lab", "containers": []}})
        self.assertEqual(assess(apps)["nodes"]["lab"]["podShortfall"], 1)

    def test_archived_capacity(self):
        from scripts.s2_archived_capacity import compare
        reference = Path(__file__).resolve().parents[1] / "docs/experiments/s2-archived-capacity.json"
        report = read(reference)
        demand = report["demandExcludingSystem"]
        self.assertEqual(demand, dict(pods=199, cpuMilli=10345, memoryMi=21432))
        rows = report["blocks"]
        self.assertEqual(sum(r["pairs"] for r in rows), 180)
        self.assertEqual(sum(r["pairs"] for r in rows if r.get("ruledOutBeforeSystem")), 180)
        recovered, = [r for r in rows if r.get("archive")]
        self.assertEqual((recovered["block"], recovered["matchedFiles"]), ("1712-medium-r1", 324))
        self.assertEqual(recovered["allocatable"]["pods"], 150)
        from scripts.s2_archived_capacity import recovered_snapshot
        with self.assertRaisesRegex(ValueError, "Unexpected recovery archive"):
            recovered_snapshot(reference, reference.parent)
        limits = dict(pods="150", cpu="8", memory="32Gi")
        node = {"status": {"allocatable": limits}}
        self.assertEqual(compare({"items": [node]}, demand)["minimumShortfall"],
                         dict(pods=49, cpuMilli=2345, memoryMi=0))
        limits.update(pods="199", cpu="10345m", memory="21432Mi")
        self.assertFalse(compare({"items": [node]}, demand)["ruledOutBeforeSystem"])
        with self.assertRaisesRegex(ValueError, "one archived node"):
            compare({"items": [node, node]}, demand)
