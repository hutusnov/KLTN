import json
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.run_paired_experiment import pilot
from scripts.summarize_paired_experiment import summarize, contained, measurement

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / 'benchmarks/applications/teastore/generated'


class PairedSummaryTests(unittest.TestCase):
    def test_measurement_replays_observations_and_rejects_missing_hash(self):
        # Temporary test fixture, not a new experiment or benchmark result.
        historical = ROOT / 'results/s2-integrated-final-20261014/baseline'
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            def write(name, value):
                path = folder / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(value))
            write('inputs/test.json', {})
            write('source/netpolguard/test.json', {})
            digest = hashlib.sha256((folder / 'inputs/test.json').read_bytes()).hexdigest()
            manifest = {'bundleHashes': {'test.json': digest}, 'sourceHashes': {'test.json': digest},
                        'attempts': 3, 'baselineRepeats': 3, 'case': 'synthetic-test'}
            records = []
            for index in range(6):
                location = 'raw/window-' + str(index)
                data = {name: json.loads((historical / (name + '.json')).read_text())
                        for name in ('tam', 'oam', 'report', 'evidence')}
                for name, value in data.items():
                    write(location + '/' + name + '.json', value)
                write(location + '/logical-plan.json', {'strategy': 'full-matrix',
                    'selectedRelations': [{'relationId': r['id']} for r in data['tam']['relations']]})
                records.append({'artifact': location, 'durationSeconds': 1,
                    'plannedProbes': len(data['oam']['plan']), 'mainAttempts': len(data['oam']['attempts'])})
            write('configuration.json', {'strategy': 'full-matrix', 'attempts': 3})
            write('summary/summary.json', {'baselineAccepted': True, 'cleanup': {'passed': True},
                'baselineRuns': records[:3], 'cases': [{'id': 'synthetic-test',
                'baselineBefore': records[3], 'baselineAfter': records[4], 'mutation': records[5]}]})
            checksums = {p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                         for p in folder.rglob('*') if p.is_file()}
            write('artifact-hashes.json', checksums)
            self.assertEqual(measurement(folder, manifest, 'full-matrix')['durationSeconds'], 1)
            environment = {'python': 'build-a', 'platform': 'linux', 'packages': {'PyYAML': '6.0.3'}}
            manifest['environmentLock'] = environment
            write('environment.json', environment)
            with self.assertRaisesRegex(ValueError, 'absent from hash'):
                measurement(folder, manifest, 'full-matrix')
            checksums['environment.json'] = hashlib.sha256((folder / 'environment.json').read_bytes()).hexdigest()
            write('artifact-hashes.json', checksums)
            self.assertEqual(measurement(folder, manifest, 'full-matrix')['durationSeconds'], 1)
            manifest['environmentLock'] = dict(environment, python='build-b')
            with self.assertRaisesRegex(ValueError, 'differs from environment lock'):
                measurement(folder, manifest, 'full-matrix')
            manifest['environmentLock'] = environment
            del checksums['raw/window-5/oam.json']
            write('artifact-hashes.json', checksums)
            with self.assertRaisesRegex(ValueError, 'absent from hash'):
                measurement(folder, manifest, 'full-matrix')

    def test_preparation_is_not_runtime_and_changed_inputs_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'pilot'
            pilot(BUNDLE, out, 'peer-mismatch', pairs=2)
            report = summarize(out)
            self.assertEqual(report['status'], 'no-complete-pairs')
            self.assertEqual(len(report['excluded']), 2)
            self.assertIsNone(report['medianReductionPercent']['durationSeconds'])
            manifest = json.loads((out / 'manifest.json').read_text())
            target = out / 'bundle' / next(iter(manifest['bundleHashes']))
            target.write_text('changed')
            with self.assertRaises(ValueError):
                summarize(out)

    def test_warmup_excluded_negative_reduction_and_zero_denominator(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'pilot'
            pilot(BUNDLE, out, 'peer-mismatch', pairs=2)
            def costs(folder, manifest, strategy):
                return {'durationSeconds': 10 if strategy == 'full-matrix' else 20,
                        'plannedProbes': 10 if strategy == 'full-matrix' else 5, 'mainAttempts': 0}
            with patch('scripts.summarize_paired_experiment.measurement', side_effect=costs) as measurement:
                report = summarize(out)
            self.assertEqual(measurement.call_count, 4)
            self.assertEqual(report['medianReductionPercent']['durationSeconds'], -100)
            self.assertEqual(report['medianReductionPercent']['plannedProbes'], 50)
            self.assertIsNone(report['medianReductionPercent']['mainAttempts'])

    def test_evidence_cannot_escape_run_directory(self):
        with tempfile.TemporaryDirectory() as tmp, self.assertRaises(ValueError):
            contained(Path(tmp), '../outside')
