import io
import json
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import yaml
from netpolguard.cli import main

ROOT = Path(__file__).resolve().parents[1]


class WorkspaceTests(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.cfg = self.root / 'project.yaml'
        self.tam = str(ROOT / 'examples/tam/minimal.yaml')
        self.oam = str(ROOT / 'examples/oam/match.json')

    def call(self, command, *args):
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            return main([command, '-c', str(self.cfg), *args])

    def test_parity(self):
        self.assertEqual(self.call('init', '--tam', self.tam, '--oam', self.oam), 0)
        self.assertEqual(self.call('init'), 2)
        for cmd in ['doctor', 'validate', 'plan', 'test']:
            self.assertEqual(self.call(cmd), 0)
        with redirect_stdout(io.StringIO()):
            self.assertEqual(main(['run-offline', '--tam', self.tam, '--oam', self.oam,
                                   '--output-dir', str(self.root/'original')]), 0)
        for name in ['report.json', 'logical-plan.json', 'report.md']:
            files = list(self.root.rglob(name))
            self.assertEqual(len(files), 2)
            self.assertEqual(files[0].read_bytes(), files[1].read_bytes())
        self.assertEqual(len(list(self.root.rglob('report.html'))), 1)

    def test_interactive(self):
        with patch('builtins.input', side_effect=['w1 w4 8080 TCP deny', '']):
            self.assertEqual(self.call('init', '--interactive', '--manifests',
                                       str(ROOT/'examples/runtime/app.yaml')), 0)
        tam = yaml.safe_load((self.root/'tam.yaml').read_text())
        self.assertEqual(tam['relations'][0]['expected'], 'deny')
        self.assertEqual(tam['workloads'][3]['name'], 'api')

    def test_live_requires_opt_in(self):
        self.call('init', '--tam', self.tam)
        with patch('netpolguard.workspace.cluster_check') as check:
            self.assertEqual(self.call('test'), 2)
            self.assertEqual(self.call('test', '--live'), 2)
            check.assert_not_called()

    def test_runtime_view(self):
        source = self.root/'report.json'
        sample = {'exitCode': 0, 'status': 'pass', 'orchestration': {'exitCode': 3},
                  'relations': [{'source': '<script>attack()', 'classification': 'match'}]}
        source.write_text(json.dumps(sample))
        data = source.read_bytes()
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(main(['report', str(source)]), 0)
            self.assertEqual(main(['report', str(source)]), 2)
        page = source.with_suffix('.html').read_text(encoding='utf8')
        self.assertIn('Orchestration incomplete', page)
        self.assertNotIn('<script>attack()', page)
        self.assertEqual(source.read_bytes(), data)

    def test_saved_edge_cases(self):
        # Optional historical evidence is not part of every source distribution.
        samples = ROOT/'results/s2-edges-final-20261014'
        if not samples.exists():
            self.skipTest('historical OAM archive not distributed')
        for case, expected in [('all-deny', 1), ('listener-control-failure', 3),
                               ('network-control-failure', 3), ('udp', 3)]:
            with self.subTest(case=case):
                folder = samples/case
                tam, oam = str(folder/'tam.json'), str(folder/'oam.json')
                self.cfg.write_text(yaml.safe_dump(dict(tam=tam, oam=oam, output=case)))
                original = self.root/('old-'+case)
                with redirect_stdout(io.StringIO()):
                    self.assertEqual(main(['run-offline', '--tam', tam, '--oam', oam,
                                           '--output-dir', str(original)]), expected)
                self.assertEqual(self.call('test'), expected)
                left = next(original.rglob('report.json'))
                right = next((self.root/case).rglob('report.json'))
                self.assertEqual(left.read_bytes(), right.read_bytes())

    def test_runtime_dispatch(self):
        sample = ROOT/'examples/workspace/runtime.yaml'
        config = yaml.safe_load(sample.read_text())
        for key in ('tam', 'controls'):
            config[key] = str((sample.parent/config[key]).resolve())
        config['manifests'] = [str((sample.parent/p).resolve()) for p in config['manifests']]
        config['context'] = 'test-lab'
        self.cfg.write_text(yaml.safe_dump(config))
        with patch('netpolguard.workspace.cluster_check') as check, redirect_stdout(io.StringIO()):
            from netpolguard import workspace
            from argparse import Namespace
            args = Namespace(command='test', live=True, config=self.cfg)
            commands = []

            def dispatch(argv):
                if argv[0] == 'probe':
                    commands.append(argv)
                    return 3
                return main(argv)

            self.assertEqual(self.call('doctor', '--live'), 0)
            check.reset_mock()
            self.assertEqual(workspace.execute(args, dispatch), 3)
            check.assert_called_once_with('test-lab', ['kltn-s2'])
            self.assertEqual(len(commands), 1)
            self.assertIn('--allowed-namespaces', commands[0])
            config['namespaces'] = ['wrong']
            self.cfg.write_text(yaml.safe_dump(config))
            with redirect_stderr(io.StringIO()):
                self.assertEqual(workspace.execute(args, dispatch), 2)
            self.assertEqual(len(commands), 1)
