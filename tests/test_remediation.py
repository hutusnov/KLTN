from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace

from netpolguard.diff import compare
from netpolguard.runtime.runner import to_oam
from netpolguard.documents import load_document
from netpolguard.remediation.core import candidate, digest, policy, propose_rule, validate_proposal
from netpolguard.remediation.verify import verify, verdict

ROOT = Path(__file__).resolve().parents[1]


class RemediationTests(unittest.TestCase):
    def setUp(self):
        self.tam = load_document(ROOT / 'examples/runtime/tam.yaml')
        self.base = load_document(ROOT / 'examples/runtime/baseline.yaml')
        self.target = {'relationId': 'frontend-to-api', 'source': 'frontend', 'destination': 'api',
                       'port': 8080, 'protocol': 'TCP', 'classification': 'under-permission'}

    def context(self, tam, oam, current, relation):
        return {}, policy(current), self.target

    def test_rule_adds_only_exact_grant(self):
        current = load_document(ROOT / 'examples/runtime/blocked.yaml')
        original = deepcopy(current)
        with patch('netpolguard.remediation.core.context', side_effect=self.context):
            p = propose_rule(self.tam, {}, current, 'frontend-to-api')
        self.assertEqual(current, original)
        self.assertEqual(p['verificationStatus'], 'not-run')
        self.assertEqual(p['after']['spec']['ingress'][-1], {
            'from': [{'podSelector': {'matchLabels': {'app': 'frontend'}}}],
            'ports': [{'port': 8080, 'protocol': 'TCP'}]})
        validate_proposal(p, self.tam)

    def test_removing_last_peer_removes_rule_not_allow_all(self):
        current = deepcopy(self.base)
        current['spec']['ingress'][0]['from'] = [{'podSelector': {'matchLabels': {'app': 'outsider'}}}]
        self.target.update(source='outsider', relationId='outsider-to-api', classification='over-permission')
        with patch('netpolguard.remediation.core.context', side_effect=self.context):
            p = propose_rule(self.tam, {}, current, 'outsider-to-api')
        self.assertEqual(p['after']['spec']['ingress'], [])

    def test_existing_allow_does_not_generate_duplicate_grant(self):
        with patch('netpolguard.remediation.core.context', side_effect=self.context), self.assertRaises(ValueError):
            propose_rule(self.tam, {}, self.base, 'frontend-to-api')

    def test_multiport_removal_preserves_every_other_grant(self):
        self.target.update(classification='over-permission')
        current = deepcopy(self.base)
        current['spec']['ingress'][0]['ports'].append({'port': 443})
        current['spec']['ingress'][0]['ports'].append({'port': 8080, 'protocol': 'UDP'})
        original = deepcopy(current)
        with patch('netpolguard.remediation.core.context', side_effect=self.context):
            result = propose_rule(self.tam, {}, current, 'frontend-to-api')
        def grants(document):
            return {(json.dumps(peer, sort_keys=True), port['port'], port.get('protocol', 'TCP'))
                    for rule in document['spec']['ingress'] for peer in rule['from'] for port in rule['ports']}
        removed = (json.dumps({'podSelector': {'matchLabels': {'app': 'frontend'}}}, sort_keys=True), 8080, 'TCP')
        self.assertEqual(grants(result['after']), grants(original) - {removed})
        self.assertEqual(current, original)
        self.assertTrue(all(rule['from'] and rule['ports'] for rule in result['after']['spec']['ingress']))
        validate_proposal(result, self.tam)

    def test_single_peer_multiport_removal_preserves_udp_without_opening_tcp(self):
        current = deepcopy(self.base)
        self.target.update(classification='over-permission')
        peer = {'podSelector': {'matchLabels': {'app': 'frontend'}}}
        udp = {'port': 8080, 'protocol': 'UDP'}
        current['spec']['ingress'] = [{'from': [peer], 'ports': [{'port': 8080}, udp]}]
        with patch('netpolguard.remediation.core.context', side_effect=self.context):
            result = propose_rule(self.tam, {}, current, 'frontend-to-api')
        self.assertEqual(result['after']['spec']['ingress'], [{'from': [peer], 'ports': [udp]}])

    def test_scope_and_hash_tampering_are_rejected(self):
        current = load_document(ROOT / 'examples/runtime/blocked.yaml')
        with patch('netpolguard.remediation.core.context', side_effect=self.context):
            p = propose_rule(self.tam, {}, current, 'frontend-to-api')
            changed = deepcopy(p['after'])
            changed['metadata']['namespace'] = 'default'
            with self.assertRaises(ValueError):
                candidate(self.tam, {}, current, 'frontend-to-api', changed, 'model-import', 'fix')
        p['after']['spec']['ingress'] = []
        with self.assertRaises(ValueError):
            validate_proposal(p, self.tam)

    def test_broad_or_nonpolicy_model_output_is_rejected(self):
        for mutate in ('kind', 'selector', 'peers'):
            p = deepcopy(self.base)
            if mutate == 'kind': p['kind'] = 'ClusterRole'
            if mutate == 'selector': p['spec']['podSelector'] = {}
            if mutate == 'peers': p['spec']['ingress'][0]['from'] = []
            with self.subTest(mutate=mutate), self.assertRaises(ValueError):
                policy(p)

    def test_wrong_namespace_cannot_execute_kubectl(self):
        current = load_document(ROOT / 'examples/runtime/blocked.yaml')
        with patch('netpolguard.remediation.core.context', side_effect=self.context):
            p = propose_rule(self.tam, {}, current, 'frontend-to-api')
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'proposal.json'
            path.write_text(json.dumps(p))
            with patch('netpolguard.remediation.verify.subprocess.run') as run, self.assertRaises(ValueError):
                verify(path, ROOT / 'examples/runtime/tam.yaml', ROOT / 'examples/runtime/controls.json',
                       'wrong-cluster', 'config', Path(directory) / 'out')
            run.assert_not_called()

    def test_target_fixed_but_new_drift_is_not_accepted(self):
        def report(labels):
            return {'executionMode': 'runtime', 'runtimeExecuted': True, 'runtimeStatus': 'complete',
                    'exitCode': 1, 'orchestration': {'exitCode': 1}, 'strategy': 'full-matrix',
                    'summary': {'totalRelations': 2, 'fullyObservedRelations': 2, 'untested': 0, 'inconclusive': 0},
                    'relations': [{'relationId': k, 'classification': v} for k, v in labels.items()]}
        before = report({'target': 'under-permission', 'other': 'match'})
        after = report({'target': 'match', 'other': 'over-permission'})
        result = verdict(before, after, 'target')
        self.assertTrue(result['targetFixed'])
        self.assertEqual(result['newDrift'], ['other'])
        self.assertFalse(result['allIntentRestored'])
        after['summary']['inconclusive'] = 1
        self.assertFalse(verdict(before, after, 'target')['completeEvidence'])

    def test_timeout_rejects_candidate_and_preserves_rollback(self):
        for stage in ('before', 'after', 'restored'):
            with self.subTest(stage=stage):
                result, changes = self.exercise_verifier(rollback='timeout-' + stage, probe_timeout=1200)
                self.assertFalse(result['accepted'])
                self.assertTrue(result['probeCleanupUnconfirmed'])
                self.assertEqual(result['probeTimeoutSeconds'], 1200)
                timed, = [c for c in result['commands'] if c['timedOut']]
                self.assertEqual(timed['step'], 'probe-' + stage)
                self.assertEqual(timed['timeoutSeconds'], 1200)
                self.assertGreaterEqual(timed['elapsedSeconds'], 0)
                self.assertEqual(len(changes), 0 if stage == 'before' else 2)
                self.assertEqual(result['restored'], stage != 'before')
                self.assertEqual(result['restoredStateMatches'], stage == 'after')

    def test_invalid_probe_timeout_before_io(self):
        for value in (0, -1, True, 1.5):
            with self.assertRaisesRegex(ValueError, 'positive probe timeout'):
                verify(None, None, None, None, None, None, probe_timeout=value)

    def exercise_verifier(self, restore_fails=False, after_fails=False, marked=True, rollback=None, probe_timeout=900, cpu='100m'):
        ns = 'npg-remediation-test'
        tam = deepcopy(self.tam)
        for workload in tam['workloads']:
            workload['namespace'] = ns
        current = load_document(ROOT / 'examples/runtime/blocked.yaml')
        current['metadata']['namespace'] = ns
        with patch('netpolguard.remediation.core.context', side_effect=self.context):
            proposal = propose_rule(tam, {}, current, 'frontend-to-api')
        state = deepcopy(current)
        state['metadata'].update(uid='unique-policy', resourceVersion='1')
        mutations = []

        def execute(args, **kwargs):
            nonlocal state
            if 'probe' in args:
                path = Path(args[args.index('--output') + 1])
                self.assertEqual(kwargs['timeout'], probe_timeout)
                self.assertEqual(args[args.index('--probe-cpu-limit') + 1], cpu)
                if rollback == 'timeout-' + path.name:
                    import subprocess
                    raise subprocess.TimeoutExpired(args, probe_timeout)
                if after_fails and path.name == 'after':
                    return SimpleNamespace(returncode=3, stdout='', stderr='probe infrastructure failure')
                if path.name == 'after' and rollback in ('annotation', 'recreated', 'changed-spec'):
                    state['metadata']['resourceVersion'] = '3'
                    state['metadata']['annotations'] = {'owner': 'lab'}
                    if rollback == 'recreated':
                        state['metadata']['uid'] = 'other-uid'
                    if rollback == 'changed-spec':
                        state['spec']['ingress'] = []
                path.mkdir()
                labels = {r['id']: 'match' for r in tam['relations']}
                restored = path.name == 'restored'
                if path.name == 'before' or (restored and rollback != 'unexpected-match'):
                    labels['frontend-to-api'] = 'under-permission'
                if restored and rollback == 'extra-drift':
                    labels[next(k for k in labels if k != 'frontend-to-api')] = 'over-permission'
                def pods(key):
                    return {r[key]: [dict(name=r[key], namespace=ns, uid=r[key], ip='10.0.0.1',
                                          node='n', labels={})] for r in tam['relations']}

                config = dict(attempts=3, timeoutSeconds=1, retryIntervalSeconds=0, settleSeconds=0)
                evidence = dict(runId=path.name, sourceInventory=pods('source'),
                                originalInventory=pods('destination'))
                oam = to_oam(tam, evidence, config)
                for r, probe in zip(tam['relations'], oam['plan'], strict=True):
                    allow = (r['expected'] == 'allow') == (labels[r['id']] == 'match')
                    for i in range(1, 4):
                        oam['attempts'].append(dict(probeId=probe['id'], number=i,
                            startedAt='2026-10-13T12:00:00Z', finishedAt='2026-10-13T12:00:01Z',
                            outcome='connected' if allow else 'timeout', reason='fixture',
                            checks=dict(workloadsReady=True, policySettled=True,
                                        controlsHealthy=True, listenerVerified=True)))
                from fixture_controls import attach_controls
                evidence.update(mode='dedicated', status='complete', inventoryStable=True,
                    barrierBefore=[1], barrierAfter=[1], effectiveConfig=config,
                    cleanup=[dict(namespace=ns, name=k, deleted=True) for k in evidence['sourceInventory']],
                    selection=dict(strategy='full-matrix', relationIds=sorted(labels),
                                   tamSha256=oam['metadata']['tamSha256']), samples=[])
                for trial in oam['attempts']:
                    probe = next(p for p in oam['plan'] if p['id'] == trial['probeId'])
                    src = probe['source']['uid']
                    evidence['samples'].append(dict(source=src, destination='api', sourcePod=src,
                        destinationPod='api', port=8080, protocol='TCP', attempt=trial['number'],
                        startedAt=trial['startedAt'], endedAt=trial['finishedAt'], outcome=trial['outcome'],
                        message=trial['reason']))
                attach_controls(evidence['samples'])
                if rollback == 'raw-' + path.name:
                    evidence['samples'][0]['controlEvidence']['before'][0]['healthy'] = False
                (path / 'tam.json').write_text(json.dumps(tam))
                (path / 'evidence.json').write_text(json.dumps(evidence))
                report = compare(tam, oam)
                code = report['exitCode']
                report.update(executionMode='runtime', runtimeExecuted=True,
                              runtimeStatus='complete', orchestration={'exitCode': code, 'connectivityExitCode': code, 'status': 'complete'})
                if rollback == 'mismatch-' + path.name:
                    oam['attempts'][0]['checks']['controlsHealthy'] = False
                (path / 'oam.json').write_text(json.dumps(oam))
                if restored and rollback == 'reused':
                    report['runId'] = oam['metadata']['runId'] = 'run-before'
                    (path / 'oam.json').write_text(json.dumps(oam))
                if restored and rollback == 'missing':
                    report['relations'].pop()
                (path / 'report.json').write_text(json.dumps(report))
                return SimpleNamespace(returncode=code, stdout='', stderr='')
            if 'namespace' in args:
                value = {'metadata': {'labels': {'netpolguard.io/purpose': 'remediation-sandbox' if marked else 'other'}}}
            elif 'replace' in args:
                value = json.loads(kwargs['input'])
                if '--dry-run=server' not in args:
                    if restore_fails and len(mutations) == 1:
                        return SimpleNamespace(returncode=1, stdout='', stderr='restore failed')
                    mutations.append(deepcopy(value))
                    self.assertEqual(value['metadata']['resourceVersion'], state['metadata']['resourceVersion'])
                    state = deepcopy(value)
                    state['metadata']['resourceVersion'] = str(int(state['metadata']['resourceVersion']) + 1)
                    value = deepcopy(state)
            elif 'api-ingress' in args:
                value = deepcopy(state)
            else:
                value = {'items': [deepcopy(state)]}
            return SimpleNamespace(returncode=0, stdout=json.dumps(value), stderr='')

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name, value in [('tam', tam), ('proposal', proposal), ('controls', {'sentinel': {'namespace': ns}})]:
                (root / (name + '.json')).write_text(json.dumps(value))
            with patch('netpolguard.remediation.verify.subprocess.run', side_effect=execute):
                result = verify(root / 'proposal.json', root / 'tam.json', root / 'controls.json',
                                'lab', 'lab-config', root / 'result', probe_timeout=probe_timeout, probe_cpu_limit=cpu)
            self.assertTrue((root / 'result/verification.json').exists())
        return result, mutations

    def test_live_empty_ingress_only(self):
        from netpolguard.remediation.verify import live_digest, digest, policy
        after = policy(load_document(ROOT / 'examples/runtime/blocked.yaml'))
        before = deepcopy(after)
        before['spec']['ingress'] = []
        live = deepcopy(before)
        del live['spec']['ingress']
        self.assertEqual(live_digest(live, before, after), digest(before))
        live['metadata']['namespace'] = 'other'
        self.assertNotEqual(live_digest(live, before, after), digest(before))

    def test_verifier_propagates_cpu_limit(self):
        result, _ = self.exercise_verifier(cpu='1000m')
        self.assertTrue(result['accepted'])
        self.assertEqual(result['probeCpuLimit'], '1000m')

    def test_verifier_rejects_report_inconsistent_with_observations(self):
        for stage in ('before', 'after', 'restored'):
            with self.subTest(stage=stage):
                result, changes = self.exercise_verifier(rollback='mismatch-' + stage)
                self.assertFalse(result['accepted'])
                self.assertEqual(len(changes), 0 if stage == 'before' else 2)
                field = 'restoreError' if stage == 'restored' else 'error'
                self.assertIn('OAM replay differs', result[field])

    def test_verifier_restores_original_after_success(self):
        result, changes = self.exercise_verifier()
        self.assertTrue(result['accepted'])
        self.assertTrue(result['humanReviewRequired'])
        self.assertEqual(len(changes), 2)

        self.assertTrue(result['restoredStateProbed'])
        self.assertTrue(result['restoredStateMatches'])

    def test_concurrent_metadata_invalidates_measurement_but_survives_restore(self):
        result, changes = self.exercise_verifier(rollback='annotation')
        self.assertFalse(result['accepted'])
        self.assertIn('changed during measurement', result['error'])
        self.assertTrue(result['restoredStateMatches'])
        self.assertEqual(set(result['rawReplays']), {'before', 'after', 'restored'})
        self.assertEqual(changes[-1]['metadata']['annotations'], {'owner': 'lab'})

    def test_concurrent_spec_or_uid_change_prevents_overwrite(self):
        for mode in ('recreated', 'changed-spec'):
            with self.subTest(mode=mode):
                result, changes = self.exercise_verifier(rollback=mode)
                self.assertFalse(result['accepted'])
                self.assertFalse(result['restored'])
                self.assertIn('refusing overwrite', result['restoreError'])
                self.assertEqual(len(changes), 1)

    def test_restored_policy_alone_is_insufficient(self):
        for mode in ('unexpected-match', 'extra-drift', 'reused', 'missing'):
            with self.subTest(mode=mode):
                result, changes = self.exercise_verifier(rollback=mode)
                self.assertEqual(len(changes), 2)
                self.assertTrue(result['restored'])
                self.assertFalse(result['restoredStateMatches'])
                self.assertFalse(result['accepted'])
                self.assertIn('restoreError', result)

    def test_verifier_restores_after_probe_failure(self):
        result, changes = self.exercise_verifier(after_fails=True)
        self.assertFalse(result['accepted'])
        self.assertTrue(result['restored'])
        self.assertEqual(len(changes), 2)

    def test_restore_failure_blocks_acceptance(self):
        result, _ = self.exercise_verifier(restore_fails=True)
        self.assertFalse(result['accepted'])
        self.assertIn('restoreError', result)

    def test_unmarked_namespace_cannot_be_changed(self):
        result, changes = self.exercise_verifier(marked=False)
        self.assertFalse(result['accepted'])
        self.assertEqual(changes, [])

    def test_rejects_changed_raw_controls_even_when_report_matches_oam(self):
        for stage in ('before', 'after', 'restored'):
            with self.subTest(stage=stage):
                result, changes = self.exercise_verifier(rollback='raw-' + stage)
                self.assertFalse(result['accepted'])
                self.assertEqual(len(changes), 0 if stage == 'before' else 2)
                field = 'restoreError' if stage == 'restored' else 'error'
                self.assertIn('Raw measurements differ', result[field])
