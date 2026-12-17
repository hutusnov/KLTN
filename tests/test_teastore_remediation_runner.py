from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

from scripts.prepare_teastore_remediation import prepare
from scripts.run_teastore_remediation import assess, main

SOURCE = Path(__file__).resolve().parents[1] / 'benchmarks/applications/teastore/generated'


class TeaStoreRemediationRunnerTests(unittest.TestCase):
    def test_rejects_partial_duplicate_and_wrong_drift_reports(self):
        labels = {'r1': 'under-permission', 'r2': 'match'}
        report = {'executionMode': 'runtime', 'runtimeExecuted': True, 'runtimeStatus': 'complete',
                  'orchestration': {'exitCode': 1}, 'exitCode': 1, 'strategy': 'full-matrix',
                  'summary': {'totalRelations': 2, 'fullyObservedRelations': 2, 'untested': 0, 'inconclusive': 0},
                  'relations': [{'relationId': k, 'classification': v} for k, v in labels.items()]}
        self.assertTrue(assess(report, labels))
        partial = deepcopy(report)
        partial['summary']['fullyObservedRelations'] = 1
        self.assertFalse(assess(partial, labels))
        duplicate = deepcopy(report)
        duplicate['relations'].append(duplicate['relations'][0])
        self.assertFalse(assess(duplicate, labels))
        wrong = deepcopy(report)
        wrong['relations'][0]['classification'] = 'over-permission'
        self.assertFalse(assess(wrong, labels))

    def test_wrong_context_never_calls_subprocess(self):
        with patch('scripts.run_teastore_remediation.subprocess.run') as execute:
            with self.assertRaises(SystemExit):
                main(['--context', 'production', '--kubeconfig', 'unused', '--bundle', str(SOURCE),
                      '--case', 'peer-mismatch', '--output', 'unused'])
            execute.assert_not_called()

    def test_namespace_creation_failure_never_deletes_or_applies(self):
        commands = []
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'run'

            def execute(command, **kwargs):
                commands.append(command)
                if command[0] != 'kubectl':
                    namespace = command[command.index('--namespace') + 1]
                    prepare(SOURCE, namespace, command[command.index('--output') + 1])
                    return SimpleNamespace(returncode=0, stdout='', stderr='')
                self.assertIn('create', command)
                return SimpleNamespace(returncode=1, stdout='', stderr='already exists')

            counters = [SimpleNamespace(children_user=u, children_system=s)
                        for u, s in [(10, 2), (12, 3), (12, 3), (12.5, 3.25)]]
            with patch('scripts.run_teastore_remediation.subprocess.run', side_effect=execute), \
                 patch('scripts.run_teastore_remediation.sys.platform', 'linux'), \
                 patch('scripts.run_teastore_remediation.os.times', side_effect=counters):
                code = main(['--context', 'kind-netpolguard-aws', '--kubeconfig', 'test-only',
                             '--bundle', str(SOURCE), '--case', 'peer-mismatch', '--output', str(out)])
            result = json.loads((out / 'verification.json').read_text())
            self.assertEqual(code, 1)
            self.assertFalse(result['passed'])
            self.assertFalse(result['namespaceDeleted'])
            self.assertFalse(any('delete' in c or 'apply' in c for c in commands))
            first, failed = result['commands']
            self.assertEqual(first['childProcessResources']['cpuUserSeconds'], 2)
            self.assertEqual(failed['childProcessResources']['cpuUserSeconds'], 0.5)
            self.assertEqual(failed['childProcessResources']['cpuSystemSeconds'], 0.25)
            self.assertEqual(failed['childProcessResources']['scope'], 'reaped-child-processes')
            self.assertFalse(failed['childProcessResources']['memoryMeasured'])
            progress = json.loads((out / 'progress.json').read_text())
            self.assertEqual(progress['commands'], result['commands'])

    def test_unsupported_platform_does_not_report_zero_cpu(self):
        with tempfile.TemporaryDirectory() as tmp, \
             patch('scripts.run_teastore_remediation.sys.platform', 'win32'), \
             patch('scripts.run_teastore_remediation.os.times') as counters, \
             patch('scripts.run_teastore_remediation.subprocess.run', side_effect=OSError('unavailable')):
            out = Path(tmp) / 'run'
            self.assertEqual(main(['--context', 'kind-netpolguard-aws', '--kubeconfig', 'test-only',
                                   '--bundle', str(SOURCE), '--case', 'peer-mismatch', '--output', str(out)]), 1)
            record = json.loads((out / 'verification.json').read_text())['commands'][0]
            self.assertFalse(record['childProcessResources']['available'])
            self.assertIsNone(record['childProcessResources']['cpuUserSeconds'])
            self.assertIsNone(record['childProcessResources']['cpuSystemSeconds'])
            counters.assert_not_called()
