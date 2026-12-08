"""Summarize retained paired-pilot costs without treating untested intent as match."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from statistics import median, quantiles

from netpolguard.experiments.runner import qualified_result


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def distribution(values):
    """Descriptive inclusive quartiles; no tail or inferential estimate."""
    values = list(values)
    if any(type(v) not in (int, float) or not math.isfinite(v) for v in values):
        raise ValueError('Distribution requires finite numeric observations')
    quartiles = quantiles(values, n=4, method='inclusive') if len(values) >= 2 else None
    return {'count': len(values), 'median': median(values) if values else None,
            'q1': quartiles[0] if quartiles else None,
            'q3': quartiles[2] if quartiles else None,
            'iqr': quartiles[2] - quartiles[0] if quartiles else None,
            'quartileMethod': 'inclusive-linear-interpolation', 'inferentialClaim': False}


def contained(root, relative):
    path = (root / relative).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError('Evidence path escapes run directory')
    return path


def verify_hashes(root, expected):
    if not expected:
        raise ValueError('Empty evidence hash manifest')
    for name, digest in expected.items():
        if hashlib.sha256(contained(root, name).read_bytes()).hexdigest() != digest:
            raise ValueError('Hash mismatch: ' + name)


def measurement(folder, manifest, strategy):
    checksums = read(folder / 'artifact-hashes.json')
    def checked_read(path):
        if path.relative_to(folder).as_posix() not in checksums:
            raise ValueError('Required evidence is absent from hash manifest')
        return read(path)
    verify_hashes(folder, checksums)
    verify_hashes(folder / 'inputs', manifest['bundleHashes'])
    verify_hashes(folder / 'source/netpolguard', manifest['sourceHashes'])
    if 'environmentLock' in manifest:
        expected = manifest['environmentLock']
        if not isinstance(expected, dict) or set(expected) != {'python', 'platform', 'packages'}:
            raise ValueError('Invalid environment lock')
        observed = checked_read(folder / 'environment.json')
        if {key: observed.get(key) for key in expected} != expected:
            raise ValueError('Recorded runtime differs from environment lock')
    result = checked_read(folder / 'summary/summary.json')
    config = checked_read(folder / 'configuration.json')
    if config['strategy'] != strategy or config['attempts'] != manifest['attempts']:
        raise ValueError('Measurement configuration differs from planned strategy')
    if not result.get('baselineAccepted') or result.get('cleanup', {}).get('passed') is not True:
        raise ValueError('Baseline or cleanup not accepted')
    rows = result.get('cases', [])
    if len(rows) != 1 or rows[0]['id'] != manifest['case']:
        raise ValueError('Wrong mutation case')
    case = rows[0]
    if len(result['baselineRuns']) != manifest['baselineRepeats'] or manifest['baselineRepeats'] < 3:
        raise ValueError('Missing repeated baseline evidence')
    seen = set()
    for record in result['baselineRuns'] + [case['baselineBefore'], case['baselineAfter'], case['mutation']]:
        location = contained(folder, record['artifact'])
        if location in seen:
            raise ValueError('Repeated reference to the same measurement')
        seen.add(location)
        values = [checked_read(location / (name + '.json')) for name in ('tam', 'oam', 'report', 'evidence')]
        logical = checked_read(location / 'logical-plan.json')
        selected = [r['relationId'] for r in logical['selectedRelations']]
        baseline = record is not case['mutation']
        expected_strategy = 'full-matrix' if baseline else strategy
        if values[1]['strategy'] != expected_strategy or logical['strategy'] != expected_strategy:
            raise ValueError('Observation strategy differs from plan')
        if not qualified_result(*values, baseline=baseline, selected=None if baseline else selected):
            raise ValueError('Observation is incomplete or inconsistent')
        if not baseline and (record['plannedProbes'] != len(values[1]['plan'])
                             or record['mainAttempts'] != len(values[1]['attempts'])):
            raise ValueError('Summary counts disagree with observed evidence')
    row = case['mutation']
    costs = {key: row[key] for key in ('durationSeconds', 'plannedProbes', 'mainAttempts')}
    if any(type(v) not in (int, float) or not math.isfinite(v) or v < 0 for v in costs.values()):
        raise ValueError('Invalid measured cost')
    return costs


def summarize(root):
    root = Path(root).resolve()
    manifest = read(root / 'manifest.json')
    verify_hashes(root / 'bundle', manifest['bundleHashes'])
    paired, excluded = [], []
    for pair in manifest['schedule']:
        if pair['warmup']:
            continue
        try:
            values = {strategy: measurement(root / ('pair-%02d' % pair['pair']) / strategy, manifest, strategy)
                      for strategy in ('full-matrix', 'change-aware')}
            reductions = {key: None if values['full-matrix'][key] == 0 else
                100 * (1 - values['change-aware'][key] / values['full-matrix'][key])
                for key in values['full-matrix']}
            paired.append({'pair': pair['pair'], 'costs': values, 'reductionPercent': reductions})
        except (OSError, ValueError, KeyError, TypeError) as exc:
            excluded.append({'pair': pair['pair'], 'reason': str(exc)})
    return {'status': 'diagnostic-summary' if paired else 'no-complete-pairs',
            'pairs': paired, 'excluded': excluded, 'warmupExcluded': True,
            'descriptiveCosts': {strategy: {key: distribution(p['costs'][strategy][key] for p in paired)
                for key in ('durationSeconds', 'plannedProbes', 'mainAttempts')}
                for strategy in ('full-matrix', 'change-aware')},
            'descriptiveReductionPercent': {key: distribution(p['reductionPercent'][key]
                for p in paired if p['reductionPercent'][key] is not None)
                for key in ('durationSeconds', 'plannedProbes', 'mainAttempts')},
            'mainEvaluationEligible': False, 'resourceConsumption': None,
            'limitations': ['No CPU/RAM observations inferred from requests or limits.',
                            'Input integrity is checked; host equivalence still needs environment review.'],
            'medianReductionPercent': {key: median(values) if values else None for key in
                ('durationSeconds', 'plannedProbes', 'mainAttempts')
                for values in [[p['reductionPercent'][key] for p in paired if p['reductionPercent'][key] is not None]]}}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    report = summarize(args.input)
    with Path(args.output).open('x', encoding='utf-8') as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
