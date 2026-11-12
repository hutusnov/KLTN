from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from netpolguard.runtime.preflight import assess, main


class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.version = {'serverVersion': {'gitVersion': 'v1.33.0'}}
        self.nodes = {'items': [{'metadata': {'name': 'node'}, 'status': {'conditions': [{'type': 'Ready', 'status': 'True'}]}}]}
        self.cilium = {'metadata': {'generation': 2}, 'status': {'observedGeneration': 2,
                       'desiredNumberScheduled': 1, 'currentNumberScheduled': 1,
                       'updatedNumberScheduled': 1, 'numberReady': 1, 'numberAvailable': 1}}

    def test_ready_is_not_enforcement_verdict(self):
        result = assess(self.version, self.nodes, self.cilium)
        self.assertEqual(result['exitCode'], 0)
        self.assertFalse(result['runtimeProbesExecuted'])
        self.assertTrue(result['limitations'])

    def test_empty_nodes_and_unready_nodes_block(self):
        self.assertEqual(assess(self.version, {'items': []}, self.cilium)['exitCode'], 3)
        self.nodes['items'][0]['status']['conditions'][0]['status'] = 'Unknown'
        self.assertEqual(assess(self.version, self.nodes, self.cilium)['exitCode'], 3)

    def test_stale_or_partial_cilium_blocks(self):
        for key, value in [('observedGeneration', 1), ('desiredNumberScheduled', 0), ('updatedNumberScheduled', 0), ('numberReady', 0)]:
            cilium = deepcopy(self.cilium)
            cilium['status'][key] = value
            self.assertEqual(assess(self.version, self.nodes, cilium)['exitCode'], 3)

    def test_only_reads_with_explicit_context(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / 'new'
            responses = [Mock(returncode=0, stdout=json.dumps(x)) for x in (self.version, self.nodes, self.cilium)]
            with patch('netpolguard.runtime.preflight.subprocess.run', side_effect=responses) as run, redirect_stdout(io.StringIO()):
                self.assertEqual(main(['--context', 'lab-only', '--output', str(output)]), 0)
            for call in run.call_args_list:
                command = call.args[0]
                self.assertEqual(command[command.index('--context') + 1], 'lab-only')
                self.assertFalse(set(command) & {'apply', 'create', 'delete', 'exec'})
            self.assertTrue((output / 'preflight.json').exists())

    def test_failed_command_and_existing_output(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'run'
            with patch('netpolguard.runtime.preflight.subprocess.run', side_effect=FileNotFoundError), redirect_stdout(io.StringIO()):
                self.assertEqual(main(['--context', 'lab', '--output', str(path)]), 3)
            saved = (path / 'preflight.json').read_bytes()
            with patch('netpolguard.runtime.preflight.subprocess.run') as run, redirect_stdout(io.StringIO()):
                self.assertEqual(main(['--context', 'lab', '--output', str(path)]), 2)
                run.assert_not_called()
            self.assertEqual(saved, (path / 'preflight.json').read_bytes())
