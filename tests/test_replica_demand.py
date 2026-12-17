import unittest

from netpolguard.experiments.runner import full_matrix_demand, resource_preflight
from netpolguard.runtime.core import ValidationError
from scripts.audit_replica_demand import ROOT, load, read, report


class ReplicaDemandTests(unittest.TestCase):
    def test_historical_binding_and_profiles(self):
        data = report()
        self.assertEqual(data, read(ROOT.parent / "docs/experiments/replica-demand.json"))
        old = data["historical"]["originalRecordedVersion"]
        current = data["historical"]["currentOnSameCapacity"]
        self.assertNotEqual(old["tamSha256"], current["tamSha256"])
        self.assertEqual((old["relations"], current["relations"]), (214, 216))
        self.assertEqual((old["preflight"]["podShortfall"], current["preflight"]["podShortfall"]), (33, 35))
        self.assertEqual(len(data["oneAppWithoutSystemOrHeadroom"]), 8)

    def test_reject_insufficient_room_for_replicas(self):
        app, tam, controls = load("teastore", 6)
        limits = dict(cpu="16", memory="32Gi", pods="66")
        nodes = {"items": [{"status": {"conditions": [{"type": "Ready", "status": "True"}],
                                       "allocatable": limits}}]}
        def run():
            return resource_preflight(nodes, {"items": []}, app["items"], tam, 1024, controls=controls)
        result = run()
        self.assertEqual((result["probePods"], result["plannedPodPairs"]), (32, 356))
        self.assertEqual(result["podShortfall"], 1)
        self.assertFalse(result["passed"])
        limits["pods"] = "67"
        self.assertTrue(run()["passed"])
        limits["memory"] = "9647Mi"
        self.assertEqual(run()["memoryShortfallMi"], 1)
        self.assertFalse(run()["passed"])

    def test_renamed_control_and_shared_source(self):
        app, tam, controls = load("online-boutique", 3)
        witness = next(w for w in tam["workloads"] if w["id"] == controls["listenerSource"])
        witness["id"] = controls["listenerSource"] = "custom-listener"
        self.assertEqual(full_matrix_demand(app["items"], tam, controls), (13, 117))
        controls["listenerSource"] = tam["relations"][0]["source"]
        self.assertEqual(full_matrix_demand(app["items"], tam, controls), (12, 117))
        witness["namespace"] = "wrong-namespace"
        with self.assertRaisesRegex(ValidationError, "Missing Deployment"):
            full_matrix_demand(app["items"], tam, controls)

    def test_cpu_bound_ignores_reserved_nodes_and_counts_pending_requests(self):
        app, tam, controls = load("train-ticket", 1)
        def node(name, cpu, taints):
            return {"metadata": {"name": name}, "spec": {"taints": taints},
                    "status": {"conditions": [{"type": "Ready", "status": "True"}],
                               "allocatable": {"cpu": cpu, "memory": "20Gi", "pods": "150"}}}
        worker = node("worker", "5814m", [])
        nodes = {"items": [worker, node("reserved", "32", [{"effect": "NoSchedule"}])]}
        pods = {"items": [{"spec": {"nodeName": "reserved", "containers": [{"resources": {"requests": {"cpu": "8"}}}]}},
                          {"spec": {"containers": [{"resources": {"requests": {"cpu": "0.1"}}}]}}]}
        def run():
            return resource_preflight(nodes, pods, app["items"], tam, 1024, controls=controls)
        result = run()
        self.assertFalse(result["passed"])
        self.assertEqual(result["excludedNodes"], ["reserved"])
        self.assertEqual(result["cpuShortfallMilli"], 1)
        self.assertEqual(result["probeCpuMilli"], 200)
        self.assertEqual(result["existingCpuMilli"], 100)
        worker["status"]["allocatable"]["cpu"] = "5815m"
        self.assertTrue(run()["passed"])

    def test_persistent_init_and_overhead(self):
        from netpolguard.experiments.runner import cpu_milli, pod_request
        spec = {"initContainers": [{"restartPolicy": "Always", "resources": {"requests": {"cpu": "100m"}}},
                                   {"resources": {"requests": {"cpu": "0.8"}}}],
                "containers": [{"resources": {"requests": {"cpu": "0.5"}}}], "overhead": {"cpu": "10m"}}
        self.assertEqual(pod_request(spec, "cpu"), 910)
        spec["containers"][0]["resources"]["requests"]["cpu"] = "1"
        self.assertEqual(pod_request(spec, "cpu"), 1110)
        for invalid in ["-1", "0.0001", "NaN", "2Gi"]:
            with self.assertRaises(ValidationError):
                cpu_milli(invalid)

class PlacementTests(unittest.TestCase):
    def setUp(self):
        self.app, self.tam, self.controls = load('train-ticket', 1)
        self.deployments = self.app['items']
        self.pods = {'items': []}
        for d in self.deployments:
            if d['kind'] != 'Deployment':
                continue
            m, template = d['metadata'], d['spec']['template']
            self.pods['items'].append({
                'metadata': dict(template['metadata'], namespace=m['namespace'], uid=m['name']),
                'spec': dict(template['spec'], nodeName='a')})
        self.nodes = {'items': [
            {'metadata': {'name': n}, 'status': {
                'conditions': [{'type': 'Ready', 'status': 'True'}],
                'allocatable': {'pods': '110', 'cpu': '8', 'memory': '12Gi'}}} for n in ('a', 'b')]}

    def run_check(self):
        from netpolguard.experiments.runner import probe_placement
        return probe_placement(self.nodes, self.pods, self.deployments, self.tam, self.controls)

    def test_idle_second_node_cannot_host_probes_for_first(self):
        result = self.run_check()
        self.assertFalse(result['passed'])
        self.assertEqual(result['probePods'], 40)
        self.assertEqual(result['nodes']['a']['podShortfall'], 1)
        for pod in self.pods['items'][::2]:
            pod['spec']['nodeName'] = 'b'
        result = self.run_check()
        self.assertTrue(result['passed'])
        self.assertEqual(set(result['nodes']), {'a', 'b'})
        self.assertEqual(sum(r['probePods'] for r in result['nodes'].values()), 40)

    def test_exact_fit_and_local_limits(self):
        node = self.nodes['items'][0]
        limits = node['status']['allocatable']
        limits.update(pods='111', cpu='5715m', memory='7688Mi')
        self.assertTrue(self.run_check()['passed'])
        limits.update(cpu='5714m', memory='7687Mi')
        row = self.run_check()['nodes']['a']
        self.assertFalse(row['passed'])
        self.assertEqual((row['cpuShortfallMilli'], row['memoryShortfallMi']), (1, 1))
        node['spec'] = {'unschedulable': True}
        self.assertFalse(self.run_check()['nodes']['a']['eligible'])

    def test_missing_sources_abort(self):
        self.pods['items'].clear()
        with self.assertRaises(ValidationError):
            self.run_check()
