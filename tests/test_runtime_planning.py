from copy import deepcopy
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from netpolguard.diff import compare
from netpolguard.oam import tam_digest
from netpolguard.runtime.runner import run, to_oam
from netpolguard.runtime.core import ValidationError
from netpolguard.cli import main
import test_runtime_integration as fixtures


class RuntimePlanningTests(unittest.TestCase):
    def setUp(self):
        fixture = fixtures.IntegrationTests()
        fixture.setUp()
        self.tam, self.evidence, self.config = fixture.tam, fixture.evidence, fixture.config

    def test_selected_relations_keep_original_tam_hash_and_untested(self):
        chosen = [self.tam['relations'][0]['id']]
        oam = to_oam(self.tam, self.evidence, self.config, relation_ids=chosen, strategy='change-aware')
        self.assertEqual({p['relationId'] for p in oam['plan']}, set(chosen))
        self.assertEqual(oam['metadata']['tamSha256'], tam_digest(self.tam))
        self.assertEqual(oam['strategy'], 'change-aware')
        report = compare(self.tam, oam)
        self.assertEqual(report['summary']['untested'], len(self.tam['relations']) - 1)
        self.assertNotEqual(report['exitCode'], 0)

    def test_backend_receives_only_selected_flows(self):
        relation = self.tam['relations'][0]
        captured = {}
        def backend(*args, **kwargs):
            captured.update(kwargs['selected'])
            kwargs['evidence'].update(deepcopy(self.evidence))
        with patch('netpolguard.runtime.runner.dedicated_probe', side_effect=backend):
            oam, report, evidence = run(self.tam, Mock(controls=[]), 'test', attempts=2,
                relation_ids=[relation['id']], strategy='change-aware')
        self.assertEqual(len(captured), 1)
        flow = next(iter(captured))
        self.assertEqual((flow.source, flow.destination, flow.port, flow.protocol),
                         tuple(relation[k] for k in ('source', 'destination', 'port', 'protocol')))
        self.assertEqual(evidence['selection']['relationIds'], [relation['id']])
        self.assertEqual(report['orchestration']['exitCode'], 3)

    def test_empty_selection_never_calls_backend(self):
        with patch('netpolguard.runtime.runner.dedicated_probe') as backend:
            oam, report, evidence = run(self.tam, Mock(controls=[]), 'test',
                                      relation_ids=[], strategy='change-aware')
        backend.assert_not_called()
        self.assertEqual(oam['plan'], [])
        self.assertEqual(evidence['status'], 'not-run')
        self.assertEqual(report['orchestration']['exitCode'], 3)
        self.assertFalse(report['runtimeExecuted'])

    def test_invalid_selection_rejected_before_backend(self):
        for kwargs in ({'relation_ids': ['unknown'], 'strategy': 'change-aware'},
                       {'relation_ids': [], 'strategy': 'full-matrix'},
                       {'relation_ids': 'not-a-list'}, {'strategy': 'invalid'}):
            with self.subTest(kwargs=kwargs), patch('netpolguard.runtime.runner.dedicated_probe') as backend:
                with self.assertRaises(ValidationError):
                    run(self.tam, Mock(controls=[]), 'test', **kwargs)
                backend.assert_not_called()

    def test_full_matrix_default_stays_compatible(self):
        def backend(*args, **kwargs):
            kwargs['evidence'].update(deepcopy(self.evidence))
        with patch('netpolguard.runtime.runner.dedicated_probe', side_effect=backend):
            oam, report, _ = run(self.tam, Mock(controls=[]), 'test', attempts=2)
        self.assertEqual(oam['strategy'], 'full-matrix')
        self.assertEqual(report['orchestration']['exitCode'], 0)

    def test_cli_empty_change_plan_saves_plan_without_backend(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as temp:
            snapshot = Path(temp) / 'snapshot.json'
            snapshot.write_text('[]')
            output = Path(temp) / 'run'
            tam = str(root / 'examples/runtime/tam.yaml')
            args = ['probe', '--tam', tam, '--controls', str(root / 'examples/runtime/controls.json'),
                    '--context', 'test-only', '--output', str(output), '--strategy', 'change-aware',
                    '--baseline-tam', tam, '--before', str(snapshot), '--after', str(snapshot)]
            with patch('netpolguard.runtime.runner.RuntimeClient', return_value=Mock(controls=[])), \
                 patch('netpolguard.runtime.runner.dedicated_probe') as backend, redirect_stdout(io.StringIO()):
                self.assertEqual(main(args), 3)
            backend.assert_not_called()
            self.assertEqual(json.loads((output / 'logical-plan.json').read_text())['selectedRelations'], [])
            self.assertEqual(json.loads((output / 'oam.json').read_text())['strategy'], 'change-aware')
            self.assertIn('manifestDigests', json.loads((output / 'evidence.json').read_text())['planning'])
