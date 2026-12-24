from copy import deepcopy
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

from netpolguard.tam import load_tam
from netpolguard.diff import compare
from netpolguard.runtime.core import ValidationError
from netpolguard.runtime.runner import RuntimeClient, backend_tam, run, to_oam

ROOT = Path(__file__).resolve().parents[1]


def original_pod(probe):
    return dict(probe, uid='orig-' + probe['uid'], ip=probe['ip'].replace('10.0.', '10.1.'))


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tam = load_tam(ROOT / 'examples/runtime/tam.yaml')
        self.config = {'attempts': 2, 'timeoutSeconds': 1, 'retryIntervalSeconds': 0, 'settleSeconds': 0}
        addresses = {k: f'10.0.0.{i}' for i, k in enumerate(('api', 'frontend', 'outsider', 'control'), 1)}
        def pod(name):
            return {'name': name, 'namespace': 'kltn-s2', 'uid': name, 'ip': addresses[name], 'node': 'n', 'labels': {}}
        self.evidence = {'runId': 'abc', 'status': 'complete', 'inventoryStable': True,
            'barrierBefore': [{'revision': 1}], 'barrierAfter': [{'revision': 1}],
            'sourceInventory': {s: [pod(s)] for s in ('frontend', 'outsider', 'control')},
            'originalInventory': {'api': [pod('api')]},
            'sourceControls': [{'sourceUID': s, 'healthy': True} for s in ('frontend', 'outsider', 'control')], 'samples': []}
        for source in ('frontend', 'outsider', 'control'):
            for number in (1, 2):
                self.evidence['samples'].append({'source': source, 'destination': 'api', 'port': 8080, 'protocol': 'TCP',
                    'sourcePod': source, 'destinationPod': 'api', 'attempt': number,
                    'startedAt': '2026-10-13T12:00:00Z', 'endedAt': '2026-10-13T12:00:01Z',
                    'outcome': 'policy-denied' if source == 'outsider' else 'connected',
                    'rawOutcome': 'timeout' if source == 'outsider' else 'connected'})

        from fixture_controls import attach_controls
        attach_controls(self.evidence['samples'])

    def test_topology_audit_replays_ten_simulated_stages(self):
        import json
        import tempfile
        from scripts.audit_multinode import audit, documents, placement, STAGES
        from scripts.prepare_multinode_fixture import prepare
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            inputs = root / 'fixtures'
            plans = prepare(inputs, 'worker-a', 'worker-b')
            for layout, entry in plans.items():
                paths = inputs / layout
                tam, = documents(paths, 'tam.yaml')
                controls, = documents(paths, 'controls.json')
                nodes = entry['expectedNodes']
                ns = entry['namespace']
                for i, phase in enumerate(STAGES):
                    folder = root / layout / phase
                    folder.mkdir(parents=True)
                    state = 'baseline' if phase.startswith('restored') else phase
                    e = deepcopy(self.evidence)
                    config = dict(self.config, attempts=1)
                    e.update(runId=layout+'-'+phase, runStartedAt=f'2026-10-13T12:0{i}:00Z',
                             effectiveConfig=config, controlConfig=controls, cleanup=[], sourceMapping=[],
                             policySnapshot={'policies': [documents(paths, 'controls-app.yaml')[-1],
                                                          documents(paths, state+'.yaml')[0]]})
                    e['controlInventory'] = [dict(e['originalInventory']['api'][0], name='npg-sentinel',
                                                  uid='sentinel', labels={'app': 'npg-sentinel'})]
                    for src in e['sourceInventory']:
                        e['originalInventory'][src] = [original_pod(e["sourceInventory"][src][0])]
                        e['sourceMapping'].append(dict(namespace=ns, probeName=src, originalUID='orig-'+src))
                        e['cleanup'].append(dict(namespace=ns, name=src, deleted=True))
                    barrier = {n:dict(node=n, agentUID='agent-'+n, repositoryRevision=3, endpoints=[])
                               for n in nodes.values()}
                    for group in [*e['sourceInventory'].values(), *e['originalInventory'].values(), e['controlInventory']]:
                        for pod in group:
                            node = nodes[pod['name']]
                            pod.update(namespace=ns, node=node)
                            barrier[node]['endpoints'].append(dict(podUID=pod['uid'], revision=3, identity=10))
                    e['barrierBefore'] = e['barrierAfter'] = list(barrier.values())
                    e['samples'] = [s for s in e['samples'] if s['attempt'] == 1]
                    for sample in e['samples']:
                        for stage in ('before', 'after'):
                            sample['controlEvidence'][stage][0]['sourceUID'] = 'control'
                        if state == 'blocked' and sample['source'] == 'frontend':
                            sample['rawOutcome'] = 'timeout'
                        if state == 'open' and sample['source'] == 'outsider':
                            sample['rawOutcome'] = 'connected'
                    oam = to_oam(tam, e, config)
                    report = compare(tam, oam)
                    report['orchestration'] = {'exitCode': report['exitCode']}
                    for name, obj in [('tam', tam), ('evidence', e), ('oam', oam), ('report', report)]:
                        (folder / (name+'.json')).write_text(json.dumps(obj))
            self.assertTrue(audit(inputs, root)['allMatched'])
            for pod in (e['originalInventory']['api'][0], e['sourceInventory']['frontend'][0],
                        e['controlInventory'][0]):
                old = pod['node']
                pod['node'] = 'wrong-node'
                with self.assertRaisesRegex(ValueError, 'Wrong Pod placement'):
                    placement(e, layout, nodes)
                pod['node'] = old
            endpoint = e['barrierBefore'][0]['endpoints'][0]
            uid = endpoint['podUID']
            endpoint['podUID'] = 'unrelated-pod'
            with self.assertRaisesRegex(ValueError, 'Pod/node'):
                placement(e, layout, nodes)
            endpoint['podUID'] = uid
            e['barrierBefore'][0]['endpoints'][0]['revision'] = 2
            with self.assertRaisesRegex(ValueError, 'Endpoint state'):
                placement(e, layout, nodes)
            (inputs / layout / 'blocked.yaml').write_text('changed')
            with self.assertRaisesRegex(ValueError, 'blocked.yaml'):
                audit(inputs, root)

    def test_s2_audit_recomputes_partial_observations_and_rejects_tampering(self):
        import json
        import tempfile
        from scripts.audit_s2_pair import audit, build_plan, CONFIG, FULL, S2, RULE

        before = [{"apiVersion": "apps/v1", "kind": "Deployment",
                   "metadata": {"namespace": w["namespace"], "name": w["name"]},
                   "spec": {"template": {"metadata": {"labels": w["matchLabels"]}}}}
                  for w in self.tam["workloads"]]
        after = before + [{"apiVersion": "networking.k8s.io/v1", "kind": "NetworkPolicy",
                           "metadata": {"namespace": "kltn-s2", "name": "example"},
                           "spec": {"podSelector": {"matchLabels": {"app": "frontend"}},
                                    "policyTypes": ["Egress"], "egress": [{}]}}]
        def save(path, obj):
            path.write_text(json.dumps(obj))

        with tempfile.TemporaryDirectory() as td:
            folder = Path(td)
            save(folder / "after.json", after)
            save(folder / "order.json", {"order": [FULL, S2]})
            for strategy, seconds in ((FULL, 10), (S2, 8)):
                root = folder / strategy / "example"
                root.mkdir(parents=True)
                plan = (build_plan(self.tam) if strategy == FULL else
                        build_plan(self.tam, S2, before, after, self.tam, selection_rule=RULE))
                ids = {r["relationId"] for r in plan["selectedRelations"]}
                sources = {r["source"] for r in self.tam["relations"] if r["id"] in ids}
                e = deepcopy(self.evidence)
                e.update(runId=strategy, effectiveConfig=CONFIG, selection={"relationIds": sorted(ids),
                         "strategy": strategy, "tamSha256": plan["tamSha256"]},
                         planning={k: plan[k] for k in ("tamSha256", "manifestDigests", "selectionRule")},
                         probeResources={"cpuLimit": "1000m"}, policySnapshot={"policies": after[-1:]},
                         controlInventory=[{"uid": "sentinel", "namespace": "kltn-s2", "labels": {"role": "check"}}],
                         controlConfig={"listenerSource": "control", "sentinel": {"namespace": "kltn-s2",
                                        "podSelector": {"role": "check"}}, "ports": {"TCP": {"allow": 8090, "deny": 8091}}})
                e["samples"] = [s for s in e["samples"] if s["source"] in sources and s["attempt"] == 1]
                sources.add("control")
                e["cleanup"] = [{"deleted": True, "namespace": "kltn-s2", "name": src} for src in sources]
                for src, pods in e["sourceInventory"].items():
                    e["originalInventory"][src] = [original_pod(e["sourceInventory"][src][0])]
                e["sourceMapping"] = [{"namespace": "kltn-s2", "probeName": src, "originalUID": "orig-" + src}
                                      for src in sorted(sources)]
                e["sourceInventory"] = {k: v for k, v in e["sourceInventory"].items() if k in sources}
                for sample in e["samples"]:
                    for stage in ("before", "after"):
                        sample["controlEvidence"][stage][0]["sourceUID"] = "control"
                endpoints = [{"podUID": prefix + src, "identity": i}
                             for i, src in enumerate(sorted(sources), 1) for prefix in ("", "orig-")]
                e["barrierBefore"] = [{"endpoints": endpoints}]
                e["barrierAfter"] = deepcopy(e["barrierBefore"])
                config = dict(self.config, attempts=1, retryIntervalSeconds=0.2)
                oam = to_oam(self.tam, e, config, relation_ids=ids, strategy=strategy)
                report = compare(self.tam, oam)
                report.update(executionMode="runtime", runtimeExecuted=True, runtimeStatus=e["status"])
                report["orchestration"] = {"exitCode": report["exitCode"], "status": e["status"]}
                e["stageSeconds"] = {"probeWindow": 4 if strategy == FULL else 5}
                for key, obj in [("logical-plan", plan), ("tam", self.tam), ("evidence", e),
                                 ("oam", oam), ("report", report)]:
                    save(root / (key + ".json"), obj)
                save(root.parent / "example.time.json", {"exit": report["exitCode"], "elapsed": seconds-1})
                tick = 1 if strategy == FULL else 12
                save(root.parent / "elapsed.json", {"wallSeconds": seconds,
                     "startMonotonic": tick, "endMonotonic": tick + seconds})
            args = folder, before, {"example": self.tam}
            result = audit(*args)
            self.assertEqual(result["attempts"], {FULL: 3, S2: 1})
            self.assertEqual(report["exitCode"], 3)
            self.assertIsNone(result["sameDirectionRecall"])
            self.assertAlmostEqual(result["timeReductionPct"], 20)
            self.assertEqual(result["probeWindowReductionPct"], {"example": -25})
            save(folder / "order.json", {"order": [S2, FULL]})
            with self.assertRaisesRegex(ValueError, "incorrect order"):
                audit(*args)
            save(folder / "order.json", {"order": [FULL, S2]})
            from scripts.audit_paired_identity import identity
            subset = dict(self.tam, relations=[r for r in self.tam["relations"] if r["id"] in ids])
            for field, expected_error in [("namespace", "Original namespace"), ("identity", "Cilium identity"),
                                          ("sentinel", "Sentinel target"), ("source", "Socket sample"),
                                          ("cleanup", "Cleanup"), ("listener", "Listener target")]:
                bad = deepcopy(e)
                if field == "namespace":
                    bad["originalInventory"]["api"][0]["namespace"] = "other"
                elif field == "identity":
                    for barrier in ("barrierBefore", "barrierAfter"):
                        bad[barrier][0]["endpoints"][0]["identity"] = 999
                elif field == "sentinel":
                    bad["samples"][0]["controlEvidence"]["before"][1]["destinationUID"] = "other"
                elif field == "source":
                    bad["samples"][0]["sourcePod"] = "foreign"
                elif field == "cleanup":
                    bad["cleanup"][0]["deleted"] = False
                else:
                    bad["samples"][0]["controlEvidence"]["after"][0]["port"] = 9090
                with self.subTest(field=field), self.assertRaisesRegex(ValueError, expected_error):
                    identity(bad, subset)
            original_mapping = deepcopy(e["sourceMapping"])
            e["sourceMapping"][0]["originalUID"] = "wrong"
            save(root / "evidence.json", e)
            with self.assertRaisesRegex(ValueError, "Wrong original"):
                audit(*args)
            e["sourceMapping"] = original_mapping
            e["samples"][0]["rawOutcome"] = "timeout"
            save(root / "evidence.json", e)
            with self.assertRaisesRegex(ValueError, "Raw evidence"):
                audit(*args)
            plan["selectionRule"] = "namespace-endpoints-v1"
            save(root / "logical-plan.json", plan)
            with self.assertRaisesRegex(ValueError, "Wrong planner"):
                audit(*args)

    def test_s2_audit_distinguishes_omitted_from_disagreement(self):
        from scripts.audit_s2_pair import differences
        result = differences({"a": "under-permission", "b": "over-permission", "c": "over-permission"},
                             {"b": "match", "c": "over-permission"})
        self.assertEqual(result["omittedDrift"], ["a"])
        self.assertEqual(result["disagreementOnTested"], ["b"])
        self.assertEqual(result["sameDirectionRecall"], 1/3)

    def report(self):
        return compare(self.tam, to_oam(self.tam, self.evidence, self.config))

    def test_explicit_relations_only(self):
        original = deepcopy(self.tam)
        _, selected = backend_tam(self.tam)
        self.assertEqual(len(selected), 3)
        self.assertNotIn('api', {f.source for f in selected})
        self.assertEqual(self.tam, original)

    def test_roundtrip_raw_policy_denied_timeout(self):
        oam = to_oam(self.tam, self.evidence, self.config)
        self.assertEqual({p['relationId'] for p in oam['plan']}, {r['id'] for r in self.tam['relations']})
        self.assertEqual(oam['attempts'][2]['outcome'], 'timeout')
        self.assertEqual(self.report()['exitCode'], 0)

    def test_no_assumed_listener_when_all_attempts_timeout(self):
        for s in self.evidence['samples']:
            s.update(rawOutcome='timeout', outcome='timeout')
            for row in s['controlEvidence']['before'] + s['controlEvidence']['after']:
                if row['kind'] == 'listener': row['healthy'] = False
        self.assertEqual(self.report()['exitCode'], 3)

    def test_mixed_attempts_remain_inconclusive(self):
        self.evidence['samples'][0]['rawOutcome'] = 'timeout'
        self.assertEqual(self.report()['exitCode'], 3)

    def test_audit_runtime_rebuilds_raw_evidence_without_cluster(self):
        import json
        import tempfile
        from netpolguard.oam import tam_digest
        from netpolguard.runtime.audit import audit_runtime

        raw = deepcopy(self.evidence)
        raw.update(mode="dedicated", effectiveConfig=self.config,
                   selection=dict(strategy="full-matrix", tamSha256=tam_digest(self.tam),
                                  relationIds=sorted(r["id"] for r in self.tam["relations"])),
                   cleanup=[dict(namespace=p["namespace"], name=p["name"], deleted=True)
                            for group in raw["sourceInventory"].values() for p in group])
        oam = to_oam(self.tam, raw, self.config)
        report = compare(self.tam, oam)
        report.update(runtimeStatus="complete", executionMode="runtime", runtimeExecuted=True,
                      orchestration=dict(status="complete", exitCode=0, connectivityExitCode=0))
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            tam = ROOT / "examples/runtime/tam.yaml"
            files = dict(tam=self.tam, evidence=raw, oam=oam, report=report)
            for key, value in files.items():
                (folder / (key + ".json")).write_text(json.dumps(value))
            result = audit_runtime(tam, folder)
            self.assertEqual(result["exitCode"], 0, result)
            self.assertFalse(result["runtimeExecuted"])
            self.assertEqual(audit_runtime(folder / "absent.yaml", folder)["exitCode"], 2)
            for key, change in [
                ("tam", lambda d: d["relations"].pop()),
                ("evidence", lambda d: d["samples"].pop()),
                ("evidence", lambda d: d["cleanup"].pop()),
                ("evidence", lambda d: d["selection"].update(strategy="change-aware")),
                ("oam", lambda d: d["attempts"].pop()),
                ("report", lambda d: d["orchestration"].update(exitCode=3)),
            ]:
                with self.subTest(file=key):
                    obj = deepcopy(files[key])
                    change(obj)
                    path = folder / (key + ".json")
                    path.write_text(json.dumps(obj))
                    self.assertEqual(audit_runtime(tam, folder)["exitCode"], 3)
                    path.write_text(json.dumps(files[key]))

    def test_missing_attempt_keeps_full_plan(self):
        self.evidence['samples'].pop()
        oam = to_oam(self.tam, self.evidence, self.config)
        self.assertEqual(len(oam['plan']), 3)
        self.assertEqual(self.report()['exitCode'], 3)

    def test_barrier_change_and_each_missing_check_prevent_pass(self):
        base = deepcopy(self.evidence)
        for change in ({'inventoryStable': False}, {'barrierAfter': []}):
            self.evidence = {**deepcopy(base), **change}
            self.assertEqual(self.report()['exitCode'], 3)

    def test_refused_not_under_permission(self):
        for s in self.evidence['samples'][:2]:
            s.update(rawOutcome='socket-error', errno=111)
        self.assertEqual(self.report()['exitCode'], 3)

    def test_udp_response_and_timeout_not_deny(self):
        for r in self.tam['relations']:
            r['protocol'] = 'UDP'
        for s in self.evidence['samples']:
            s['protocol'] = 'UDP'
            s['controlEvidence']['protocol'] = 'UDP'
            for row in s['controlEvidence']['before'] + s['controlEvidence']['after']:
                row['protocol'] = 'UDP'
        oam = to_oam(self.tam, self.evidence, self.config)
        self.assertEqual(oam['attempts'][0]['outcome'], 'response')
        self.assertEqual(self.report()['exitCode'], 3)

    def test_no_invented_attempt_on_exec_failure(self):
        del self.evidence['samples'][0]['startedAt']
        oam = to_oam(self.tam, self.evidence, self.config)
        self.assertEqual(len(oam['attempts']), 5)
        self.assertEqual(self.report()['exitCode'], 3)

    def test_drift_survives_another_missing_probe(self):
        for s in self.evidence['samples'][2:4]:
            s['rawOutcome'] = 'connected'
        self.evidence['samples'].pop(0)
        report = self.report()
        self.assertEqual(report['exitCode'], 1)
        self.assertEqual(report['summary']['over-permission'], 1)
        self.assertLess(report['summary']['coverage'], 1)

    def test_cpu_limit_reaches_backend_and_evidence(self):
        with patch('netpolguard.runtime.runner.dedicated_probe', side_effect=ValidationError('gate timeout')) as backend:
            with self.assertRaises(ValidationError):
                run(self.tam, Mock(), 'test', probe_cpu_limit='0m')
            backend.assert_not_called()
            _, _, evidence = run(self.tam, Mock(controls=[]), 'test', probe_cpu_limit='1000m')
            self.assertEqual(backend.call_args.kwargs['probe_cpu_limit'], '1000m')
            self.assertEqual(evidence['effectiveConfig']['probeCpuLimit'], '1000m')

    def test_gate_failure_yields_empty_plan_no_fake_success(self):
        client = Mock(controls=[])
        with patch('netpolguard.runtime.runner.dedicated_probe', side_effect=ValidationError('gate timeout')):
            oam, report, evidence = run(self.tam, client, 'test')
        self.assertEqual(oam['attempts'], [])
        self.assertEqual(report['exitCode'], 3)
        self.assertEqual(evidence['status'], 'failed')

    def test_second_replica_changes_between_list_and_get(self):
        client = RuntimeClient(self.tam, 'test')
        records = [dict(name=n, namespace='kltn-s2', uid=n, labels={'app': 'frontend'})
                   for n in ('a', 'b')]
        deployment = dict(metadata=dict(uid='controller'), spec=dict(replicas=2),
                          status=dict(observedGeneration=1, readyReplicas=2, updatedReplicas=2))
        owner = dict(controller=True, kind='ReplicaSet', name='rs', uid='rs')
        rs = dict(metadata=dict(uid='rs', ownerReferences=[dict(
            controller=True, kind='Deployment', name=client.workloads['frontend']['name'], uid='controller')]))
        for i, record in enumerate(records):
            record.update(ip=f'10.0.0.{i + 1}', restarts={'app': 0})
        a, b = [dict(metadata=dict(r, ownerReferences=[owner]),
                     status=dict(phase='Running', podIP=r['ip'], conditions=[dict(type='Ready', status='True')],
                                 containerStatuses=[dict(name='app', restartCount=0)])) for r in records]
        for update, error in [({}, None), (dict(labels={'app': 'frontend', 'tier': 'private'}), 'labels changed'),
                              (dict(labels={}), 'labels changed'), (dict(deletionTimestamp='now'), 'terminating')]:
            with self.subTest(update=update), patch('netpolguard.runtime.runner.Kubectl.pods', return_value=records):
                client.run = Mock(side_effect=[deployment, a, rs, dict(b, metadata={**b['metadata'], **update}), rs])
                if error:
                    with self.assertRaisesRegex(ValidationError, error):
                        client.pods({'id': 'frontend'})
                    self.assertEqual(client.run.call_count, 4)
                else:
                    self.assertEqual(client.pods({'id': 'frontend'}), records)

        for update, error in [(dict(phase='Failed'), 'lost readiness'),
                              (dict(conditions=[dict(type='Ready', status='False')]), 'lost readiness'),
                              (dict(podIP='10.0.0.9'), 'IP changed'),
                              (dict(containerStatuses=[dict(name='app', restartCount=1)]), 'restart counts')]:
            with self.subTest(update=update), patch('netpolguard.runtime.runner.Kubectl.pods', return_value=records):
                client.run = Mock(side_effect=[deployment, a, rs, dict(b, status={**b['status'], **update})])
                with self.assertRaisesRegex(ValidationError, error):
                    client.pods({'id': 'frontend'})
                self.assertEqual(client.run.call_count, 4)

        with patch('netpolguard.runtime.runner.Kubectl.pods', return_value=records[:1]):
            client.run = Mock(return_value=deployment)
            with self.assertRaisesRegex(ValidationError, 'Incomplete controller inventory'):
                client.pods({'id': 'frontend'})
            client.run.assert_called_once()

    def test_wrong_controller_owner_rejected(self):
        client = RuntimeClient(self.tam, 'test')
        record = {'name': 'p', 'namespace': 'kltn-s2', 'uid': 'p', 'labels': {}}
        deployment = {'metadata': {'uid': 'correct', 'generation': 1}, 'spec': {'replicas': 1},
                      'status': {'observedGeneration': 1, 'readyReplicas': 1, 'updatedReplicas': 1}}
        pod = {'metadata': {'uid': 'p', 'ownerReferences': [{'controller': True, 'kind': 'ReplicaSet', 'name': 'rs', 'uid': 'rs'}]}}
        rs = {'metadata': {'uid': 'rs', 'ownerReferences': [{'controller': True, 'kind': 'Deployment', 'name': 'other', 'uid': 'wrong'}]}}
        record.update(ip='10.0.0.1', restarts={})
        pod['status'] = dict(phase='Running', podIP=record['ip'], conditions=[dict(type='Ready', status='True')])
        client.run = Mock(side_effect=[deployment, pod, rs])
        with patch('netpolguard.runtime.runner.Kubectl.pods', return_value=[record]):
            with self.assertRaisesRegex(ValidationError, 'different workload'):
                client.pods({'id': 'frontend'})

    def test_unsupported_attempt_count_rejected_before_backend(self):
        with patch('netpolguard.runtime.runner.dedicated_probe') as backend:
            with self.assertRaisesRegex(ValidationError, '1..5'):
                run(self.tam, Mock(), 'test', attempts=6)
            backend.assert_not_called()

    def test_all_deny_success_is_over_permission(self):
        for relation in self.tam['relations']:
            relation['expected'] = 'deny'
        for sample in self.evidence['samples']:
            sample['rawOutcome'] = 'connected'
        self.assertEqual(self.report()['summary']['over-permission'], 3)

    def test_missing_stale_failed_and_wrong_target_controls_are_inconclusive(self):
        base = deepcopy(self.evidence)
        for mutation in ('missing', 'stale', 'failed', 'target', 'protocol', 'post-listener'):
            self.evidence = deepcopy(base)
            for sample in self.evidence['samples']:
                ev = sample['controlEvidence']
                if mutation == 'missing': sample.pop('controlEvidence')
                elif mutation == 'stale': ev['sampleStartedMonotonic'] = 500
                elif mutation == 'failed': ev['before'][1]['healthy'] = False
                elif mutation == 'target': ev['destinationUID'] = 'another-pod'
                elif mutation == 'protocol': ev['protocol'] = 'UDP'
                elif mutation == 'post-listener': ev['after'][0]['healthy'] = False
            with self.subTest(mutation=mutation):
                self.assertEqual(self.report()['exitCode'], 3)

    def test_cleanup_failure_preserves_comparator_and_fails_process(self):
        def backend(*args, **kwargs):
            kwargs['evidence'].update(deepcopy(self.evidence), status='cleanup-failed')
        with patch('netpolguard.runtime.runner.dedicated_probe', side_effect=backend):
            oam, report, _ = run(self.tam, Mock(controls=[]), 'test', attempts=2)
        replay = compare(self.tam, oam)
        self.assertEqual(report['exitCode'], 0)
        self.assertEqual(report['orchestration']['exitCode'], 3)
        self.assertEqual({k: report[k] for k in replay}, replay)

    def test_ready_service_endpoint_rejected(self):
        client = RuntimeClient(self.tam, 'test')
        original = {'uid': 'original', 'namespace': 'kltn-s2', 'node': 'node', 'labels': {'app': 'frontend'}}
        probe = {**original, 'uid': 'probe', 'name': 'probe', 'ip': '10.0.0.9'}
        raw = {'metadata': {'annotations': {'netpolguard.io/probe-run': 'run'},
                           'ownerReferences': [{'uid': 'original', 'controller': True}]},
               'spec': {'containers': [{'name': 'probe'}]}}
        slice_ = {'metadata': {'namespace': 'kltn-s2', 'name': 'frontend'},
                  'endpoints': [{'targetRef': {'uid': 'probe'}, 'addresses': ['10.0.0.9'],
                                 'conditions': {'ready': True}}]}
        client.run = Mock(side_effect=[{'items': [dict(slice_, endpoints=None), slice_]}, raw])
        with self.assertRaisesRegex(ValidationError, 'ready Service endpoint'):
            client.verify_probe_safety({'frontend': [original]}, {'frontend': [probe]}, 'run')

    def test_unready_service_endpoint_and_correct_identity_recorded(self):
        client = RuntimeClient(self.tam, 'test')
        original = {'uid': 'original', 'namespace': 'kltn-s2', 'node': 'node', 'labels': {'app': 'frontend'}}
        probe = {**original, 'uid': 'probe', 'name': 'probe', 'ip': '10.0.0.9'}
        raw = {'metadata': {'annotations': {'netpolguard.io/probe-run': 'run'},
                           'ownerReferences': [{'uid': 'original', 'controller': True}]},
               'spec': {'containers': [{'name': 'probe'}]}}
        slice_ = {'metadata': {'namespace': 'kltn-s2', 'name': 'frontend'},
                  'endpoints': [{'targetRef': {'uid': 'probe'}, 'addresses': ['10.0.0.9'],
                                 'conditions': {'ready': False}}]}
        client.run = Mock(side_effect=[{'items': [dict(slice_, endpoints=None), slice_]}, raw])
        records = client.verify_probe_safety({'frontend': [original]}, {'frontend': [probe]}, 'run')
        self.assertFalse(records[0]['readyServiceMember'])
        self.assertEqual(records[0]['endpointSlices'][0]['conditions'], {'ready': False})

    def test_probe_endpoint_conditions_by_uid_or_address(self):
        client = RuntimeClient(self.tam, 'test')
        original = dict(uid='original', namespace='kltn-s2', node='node', labels={'app': 'frontend'})
        probe = dict(original, uid='probe', name='probe', ip='10.0.0.9')
        raw = {'metadata': {'annotations': {'netpolguard.io/probe-run': 'run'},
                            'ownerReferences': [{'uid': 'original', 'controller': True}]},
               'spec': {'containers': [{'name': 'probe'}]}}
        def verify(ref, addresses, conditions):
            endpoint = dict(targetRef=ref, addresses=addresses, conditions=conditions)
            group = dict(metadata=dict(namespace='kltn-s2', name='frontend'), endpoints=[endpoint])
            client.run = Mock(side_effect=[dict(items=[group]), raw])
            return client.verify_probe_safety({'frontend': [original]}, {'frontend': [probe]}, 'run')[0]
        for ref, addresses in ((None, [probe['ip']]), (dict(uid='probe'), ['10.0.0.8'])):
            for state in (True, None, 'false', 0):
                with self.subTest(ref=ref, state=state), self.assertRaisesRegex(ValidationError, 'serving'):
                    verify(ref, addresses, dict(ready=False, serving=state))
            for state in (None, {}, dict(serving=False)):
                with self.assertRaisesRegex(ValidationError, 'ready Service'):
                    verify(ref, addresses, state)
            state = dict(ready=False, serving=False)
            self.assertEqual(verify(ref, addresses, state)['endpointSlices'][0]['conditions'], state)
        self.assertEqual(verify(None, ['10.0.0.8'], dict(ready=True, serving=True))['endpointSlices'], [])

    def test_host_vm_clock_skew_does_not_invalidate_monotonic_order(self):
        for sample in self.evidence['samples']:
            for row in sample['controlEvidence']['after']:
                row['startedAt'] = '2026-10-13T11:00:00Z'
                row['finishedAt'] = '2026-10-13T11:00:01Z'
        self.assertEqual(self.report()['exitCode'], 0)
