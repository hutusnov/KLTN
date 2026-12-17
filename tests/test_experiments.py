"""S4 unit/static-contract checks; these do not qualify any new app baseline."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch

from netpolguard.experiments.runner import (Experiment, Recorder, RecordedClient, canonical_policy, compile_mutant,
    memory_mi, qualified_result, resource_preflight, validate_bundle)
from netpolguard.runtime.core import ValidationError

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / 'benchmarks/applications/online-boutique/generated'


class ExperimentTests(unittest.TestCase):
    def test_change_aware_selection_is_recorded_but_baseline_stays_full(self):
        with tempfile.TemporaryDirectory() as temp:
            experiment = Experiment(BUNDLE, Path(temp) / 'new', 'test', 'unused', strategy='change-aware')
            experiment.owned = Mock()
            common = experiment.data['app']['items'] + experiment.data['control-policies']['items']
            policies = experiment.data['baseline']['items']
            snapshot = {'apiVersion': 'v1', 'kind': 'List', 'items': common + policies}
            with patch('netpolguard.experiments.runner.RecordedClient'), \
                 patch('netpolguard.experiments.runner.run', side_effect=ValidationError('stop before cluster')) as runtime:
                with self.assertRaises(ValidationError):
                    experiment.measure('unchanged', before=snapshot, after=snapshot)
                self.assertEqual(runtime.call_args.kwargs['strategy'], 'change-aware')
                self.assertEqual(runtime.call_args.kwargs['relation_ids'], [])
                self.assertTrue((experiment.out / 'raw/unchanged/logical-plan.json').is_file())
                with self.assertRaises(ValidationError):
                    experiment.measure('baseline', baseline=True)
                self.assertEqual(runtime.call_args.kwargs['strategy'], 'full-matrix')
                self.assertEqual(set(runtime.call_args.kwargs['relation_ids']),
                                 {r['id'] for r in experiment.data['tam']['relations']})

    def setUp(self):
        self.data = validate_bundle(BUNDLE)

    def test_teastore_heap_setting_survives_upstream_java_opts_override(self):
        folder = ROOT / 'benchmarks/applications/teastore'
        startup = (folder / 'upstream/utilities/tools.descartes.teastore.dockerbase/start.sh').read_text()
        self.assertIn('export JAVA_OPTS=', startup)
        self.assertNotIn('export CATALINA_OPTS=', startup)
        data = validate_bundle(folder / 'generated')
        java = [d for d in data['app']['items'] if d['kind'] == 'Deployment' and d['metadata']['name'].startswith('teastore-') and d['metadata']['name'] != 'teastore-db']
        self.assertEqual(len(java), 6)
        for deployment in java:
            c = deployment['spec']['template']['spec']['containers'][0]
            environment = {e['name']: e.get('value') for e in c.get('env', [])}
            self.assertEqual(environment['CATALINA_OPTS'], '-Xms64m -Xmx256m')
            self.assertNotIn('JAVA_OPTS', environment)
            self.assertGreater(memory_mi(c['resources']['limits']['memory']), 512)

    def test_bundle_sources_and_images_are_frozen(self):
        for folder in (ROOT / 'benchmarks/applications').iterdir():
            if not folder.is_dir():
                continue
            data = validate_bundle(folder / 'generated')
            lock = json.loads((folder / 'source-lock.json').read_text())
            self.assertEqual(len(lock['commit']), 40)
            for name, entry in lock['files'].items():
                self.assertEqual(hashlib.sha256((folder / 'upstream' / name).read_bytes()).hexdigest(), entry['sha256'])
            for c in data['cases']:
                self.assertFalse(c['review']['evaluationEligible'])
            self.assertFalse(data['profile']['baselineAccepted'])

    def test_tam_uses_service_target_port_not_frontend_port(self):
        relations = self.data['tam']['relations']
        self.assertTrue(any(r['source'] == 'loadgenerator' and r['destination'] == 'frontend' and r['port'] == 8080 for r in relations))
        self.assertTrue(any(r['source'] == 'checkoutservice' and r['destination'] == 'emailservice' and r['port'] == 8080 for r in relations))

    def test_mutation_guards_and_baseline_immutability(self):
        baseline = self.data['baseline']['items']
        original = deepcopy(baseline)
        case = self.data['cases'][0]
        after = compile_mutant(baseline, self.data['tam'], case, self.data['profile']['namespace'])
        self.assertNotEqual(after, baseline)
        self.assertEqual(baseline, original)
        for field in ('baselineSha256', 'afterSha256', 'tamSha256'):
            bad = deepcopy(case); bad[field] = '0' * 64
            with self.assertRaises(ValidationError):
                compile_mutant(baseline, self.data['tam'], bad, self.data['profile']['namespace'])
        bad = deepcopy(case); bad['mutation']['before'] = []
        with self.assertRaises(ValueError):
            compile_mutant(baseline, self.data['tam'], bad, self.data['profile']['namespace'])

    def test_tam_cannot_escape_namespace_even_with_rehashed_bundle(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / 'bundle'; shutil.copytree(BUNDLE, target)
            tam = self.data['tam']; tam['workloads'][0]['namespace'] = 'kube-system'
            (target / 'tam.json').write_text(json.dumps(tam))
            hashes = json.loads((target / 'bundle-hashes.json').read_text())
            hashes['tam.json'] = hashlib.sha256((target / 'tam.json').read_bytes()).hexdigest()
            (target / 'bundle-hashes.json').write_text(json.dumps(hashes))
            with self.assertRaisesRegex(ValidationError, 'TAM escapes'):
                validate_bundle(target)

    def test_hash_tamper_is_rejected_before_any_cluster_call(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / 'bundle'; shutil.copytree(BUNDLE, target)
            (target / 'baseline.json').write_text('{}')
            with self.assertRaisesRegex(ValidationError, 'digest mismatch'):
                validate_bundle(target)

    def test_policy_api_default_protocol_equivalence(self):
        explicit = self.data['baseline']['items'][0]
        implicit = deepcopy(explicit)
        del implicit['spec']['ingress'][0]['ports'][0]['protocol']
        self.assertEqual(canonical_policy(explicit), canonical_policy(implicit))

    def test_memory_units_and_train_resource_gate(self):
        self.assertEqual(memory_mi('1Gi'), 1024)
        self.assertEqual(memory_mi('1024Ki'), 1)
        nodes = {'items': [{'status': {'conditions': [{'type': 'Ready', 'status': 'True'}], 'allocatable': {'memory': '8Gi', 'pods': '110'}}}]}
        data = validate_bundle(ROOT / 'benchmarks/applications/train-ticket/generated')
        result = resource_preflight(nodes, {'items': []}, data['app']['items'], data['tam'], 1024)
        self.assertFalse(result['passed'])
        self.assertEqual(result['applicationRequestsMi'], 7048)

    def test_pod_capacity_is_independent_of_memory(self):
        nodes = {'items': [{'status': {'conditions': [{'type': 'Ready', 'status': 'True'}], 'allocatable': {'memory': '100Gi', 'pods': '5'}}}]}
        result = resource_preflight(nodes, {'items': []}, self.data['app']['items'], self.data['tam'], 1024)
        self.assertFalse(result['passed'])

    def test_historical_oam_replay_and_missing_evidence_fail_closed(self):
        folder = ROOT / 'results/s2-integrated-final-20261014/baseline'
        tam, oam, report, evidence = [json.loads((folder / (n + '.json')).read_text(encoding='utf-8')) for n in ('tam', 'oam', 'report', 'evidence')]
        self.assertTrue(qualified_result(tam, oam, report, evidence, baseline=True))
        evidence['status'] = 'cleanup-failed'
        self.assertFalse(qualified_result(tam, oam, report, evidence, baseline=True))
        evidence['status'] = 'complete'
        oam['attempts'].pop()
        self.assertFalse(qualified_result(tam, oam, report, evidence, baseline=True))

    def test_selected_completion_does_not_claim_full_tam_or_baseline(self):
        from netpolguard.diff import compare
        folder = ROOT / 'results/s2-integrated-final-20261014/baseline'
        tam, oam = [json.loads((folder / (n + '.json')).read_text()) for n in ('tam', 'oam')]
        chosen = {oam['plan'][0]['relationId']}
        oam['strategy'] = 'change-aware'
        oam['plan'] = [p for p in oam['plan'] if p['relationId'] in chosen]
        ids = {p['id'] for p in oam['plan']}
        oam['attempts'] = [a for a in oam['attempts'] if a['probeId'] in ids]
        report = compare(tam, oam)
        report['orchestration'] = {'exitCode': report['exitCode']}
        evidence = {'status': 'complete'}
        self.assertTrue(qualified_result(tam, oam, report, evidence, selected=chosen))
        self.assertFalse(qualified_result(tam, oam, report, evidence))
        self.assertFalse(qualified_result(tam, oam, report, evidence, selected=chosen, baseline=True))
        self.assertFalse(qualified_result(tam, oam, report, evidence, selected=[]))
        self.assertFalse(qualified_result(tam, oam, report, evidence, selected={'unknown'}))
        oam['attempts'].pop()
        self.assertFalse(qualified_result(tam, oam, report, evidence, selected=chosen))

    def test_existing_output_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp) / 'keep.txt'; p.write_text('keep')
            with self.assertRaises(FileExistsError):
                Experiment(BUNDLE, temp, 'test', 'unused')
            self.assertEqual(p.read_text(), 'keep')

    def test_record_timeout_keeps_partial_stdout(self):
        with tempfile.TemporaryDirectory() as temp:
            recorder = Recorder(Path(temp))
            with patch('subprocess.run', side_effect=subprocess.TimeoutExpired(['test'], 1, output=b'partial')):
                with self.assertRaises(ValidationError):
                    recorder.execute(['test'])
            record = json.loads((Path(temp) / '000001.json').read_text())
            self.assertIsNone(record['exitCode'])
            self.assertEqual(record['stdout'], 'partial')
            self.assertIn('finishedAt', record)

    def test_foreign_live_policy_blocks_injector(self):
        experiment = Experiment.__new__(Experiment)
        experiment.data = self.data; experiment.ns = self.data['profile']['namespace']
        experiment.owned = Mock(); experiment.apply = Mock()
        foreign = deepcopy(self.data['baseline']['items'][0]); foreign['metadata']['name'] = 'foreign'
        experiment.get = Mock(return_value={'items': self.data['baseline']['items'] + self.data['control-policies']['items'] + [foreign]})
        with self.assertRaisesRegex(ValidationError, 'guarded previous'):
            experiment.set_policies(self.data['baseline']['items'], self.data['baseline']['items'])
        experiment.apply.assert_not_called()

    def test_namespace_ownership_change_blocks_mutation(self):
        experiment = Experiment.__new__(Experiment)
        experiment.ns = self.data['profile']['namespace']; experiment.namespace_uid = 'owned'; experiment.run_id = 'run1'
        experiment.get = Mock(return_value={'metadata': {'uid': 'replacement', 'annotations': {'netpolguard.io/experiment-run': 'run1'}}})
        with self.assertRaisesRegex(ValidationError, 'ownership changed'):
            experiment.owned()

    def test_blocked_run_has_raw_and_summary_without_namespace_mutation(self):
        with tempfile.TemporaryDirectory() as temp:
            experiment = Experiment(BUNDLE, Path(temp) / 'new', 'test', 'unused')
            experiment.kubectl = Mock()
            experiment.get = Mock(side_effect=[{'items': []}, {'items': []}])
            result = experiment.execute()
            self.assertEqual(result['status'], 'blocked')
            self.assertFalse(result['baselineAccepted'])
            self.assertTrue((experiment.out / 'artifact-hashes.json').is_file())
            self.assertEqual(experiment.kubectl.call_count, 1)  # version only

    def test_mutant_measurement_failure_still_restores_and_verifies_baseline(self):
        with tempfile.TemporaryDirectory() as temp:
            experiment = Experiment(BUNDLE, Path(temp) / 'new', 'test', 'unused', repeats=3, cases=['peer-mismatch'])
            baseline = self.data['baseline']['items']
            current = deepcopy(baseline)
            experiment.owned = Mock()
            experiment.apply = Mock()
            experiment.kubectl = Mock(return_value=Mock(stdout=json.dumps({'metadata': {'uid': 'created'}})))
            def get(args):
                if args[1] == 'nodes':
                    return {'items': [{'status': {'conditions': [{'type': 'Ready', 'status': 'True'}], 'allocatable': {'memory': '100Gi', 'pods': '1000'}}}]}
                if args[1] == 'networkpolicy':
                    return {'items': current + self.data['control-policies']['items']}
                return {'items': []}
            experiment.get = get
            transitions = []
            def set_policies(desired, previous):
                current[:] = deepcopy(desired)
                transitions.append(deepcopy(desired))
            experiment.set_policies = set_policies
            measured = []
            def measure(name, baseline=False, before=None, after=None):
                measured.append(name)
                if name.endswith('/mutant'):
                    raise ValidationError('Injected transport failure')
                return {'qualified': True}, {}
            experiment.measure = measure
            result = experiment.execute()
            self.assertEqual(result['status'], 'failed')
            self.assertIn('Injected transport failure', result['error'])
            self.assertEqual(len(transitions), 2)
            self.assertEqual(transitions[-1], baseline)
            self.assertIn('peer-mismatch/restored', measured)
            self.assertFalse(result['cases'][0]['passed'])
            self.assertTrue(result['cleanup']['passed'])

    def test_ambiguous_namespace_create_does_not_claim_cleanup(self):
        with tempfile.TemporaryDirectory() as temp:
            experiment = Experiment(BUNDLE, Path(temp) / 'new', 'test', 'unused')
            experiment.kubectl = Mock(side_effect=ValidationError('Disconnected'))
            experiment.creation_attempted = True
            experiment.get = Mock(side_effect=ValidationError('Still disconnected'))
            result = experiment.execute()
            self.assertEqual(result['status'], 'cleanup-failed')
            self.assertFalse(result['cleanup']['passed'])

    def test_probe_resource_profile_preserves_identity_and_records_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            manifest = {'kind': 'Pod', 'metadata': {'name': 'probe', 'namespace': 'example', 'labels': {'app': 'source'},
                        'annotations': {'netpolguard.io/probe-run': 'run1'}}, 'spec': {'readinessGates': [{'conditionType': 'gate'}],
                        'containers': [{'resources': {'requests': {'cpu': '5m'}, 'limits': {'cpu': '100m', 'memory': '64Mi'}}}]}}
            path = Path(temp) / 'probe.json'; path.write_text(json.dumps(manifest))
            recorder = Mock(); recorder.execute.return_value = Mock(stdout='{}')
            client = RecordedClient(self.data['tam'], 'test', recorder=recorder)
            client.run(['create', '-f', str(path), '-o', 'json'])
            submitted = json.loads(recorder.execute.call_args.kwargs['stdin'])
            self.assertEqual(submitted['metadata'], manifest['metadata'])
            self.assertEqual(submitted['spec']['readinessGates'], manifest['spec']['readinessGates'])
            self.assertEqual(submitted['spec']['containers'][0]['resources']['limits']['cpu'], '1000m')
            self.assertEqual(json.loads(path.read_text()), manifest)
