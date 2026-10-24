"""Audit saved evidence by replay, hashes and lifecycle; never invent missing runtime results."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

from netpolguard.experiments.runner import qualified_result
from netpolguard.mutations.scoring import score_case


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def audit(root):
    checks = []
    def check(name, value):
        checks.append({'name': name, 'passed': bool(value)})
    summary = read(root / 'summary/summary.json')
    hashes = read(root / 'artifact-hashes.json')
    present = {p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file() and p != root / 'artifact-hashes.json'}
    check('all-artifacts-listed', present == set(hashes))
    for name, digest in hashes.items():
        path = (root / name).resolve()
        check('safe-artifact-path/' + name, path.is_relative_to(root.resolve()))
        check('sha256/' + name, path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == digest)
    tam = read(root / 'inputs/tam.json')
    records = {}
    total_attempts = 0
    for path in sorted((root / 'raw').rglob('oam.json')):
        folder = path.parent
        oam, report, evidence = read(path), read(folder / 'report.json'), read(folder / 'evidence.json')
        baseline = folder.name != 'mutant'
        valid = qualified_result(tam, oam, report, evidence, baseline=baseline)
        relative = folder.relative_to(root).as_posix()
        records[relative] = {'qualified': valid, 'attempts': len(oam['attempts']), 'relations': report['summary'],
                             'durationSeconds': evidence.get('totalDurationSeconds')}
        total_attempts += len(oam['attempts'])
        if summary['status'] == 'passed':
            check('qualified/' + relative, valid)
        check('tam-unchanged/' + relative, read(folder / 'tam.json') == tam)
    if summary['status'] == 'passed':
        check('baseline-accepted', summary['baselineAccepted'] is True)
        check('three-initial-baselines', len(summary['baselineRuns']) >= 3)
        for result in summary['baselineRuns']:
            check('initial-baseline/' + result['artifact'], records.get(result['artifact'], {}).get('qualified'))
        cases = {c['id']: c for c in read(root / 'inputs/cases.json')}
        check('case-order-complete', [c['id'] for c in summary['cases']] == summary['caseOrder'])
        for case in summary['cases']:
            for phase in ('baselineBefore', 'mutation', 'baselineAfter'):
                check(case['id'] + '/' + phase, records.get(case[phase]['artifact'], {}).get('qualified'))
            report = read(root / case['mutation']['artifact'] / 'report.json')
            score = score_case(tam, cases[case['id']], report, diagnostic=True)
            check(case['id'] + '/metric-replay', score == case['metrics'])
            check(case['id'] + '/expected-labels', all(r['expected'] == r['predicted'] for r in score['relations']))
        check('cleanup-confirmed', summary['cleanup']['passed'] is True)
        check('diagnostic-not-main-accuracy', summary['mainEvaluationEligible'] is False)
    else:
        check('failed-or-blocked-not-passed', summary['status'] in ('blocked', 'failed', 'cleanup-failed', 'interrupted', 'incomplete'))
        if summary['status'] in ('blocked', 'interrupted'):
            check('no-baseline-acceptance', summary['baselineAccepted'] is False)
    return {'run': str(root), 'runtimeStatus': summary['status'], 'baselineAccepted': summary['baselineAccepted'],
            'auditPassed': all(c['passed'] for c in checks), 'completeMeasurements': records,
            'mainAttempts': total_attempts, 'checks': checks}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', action='append', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    output = Path(args.output); output.mkdir(parents=True, exist_ok=False)
    reports = [audit(Path(p)) for p in args.run]
    report = {'timeUTC': datetime.now(timezone.utc).isoformat(), 'meaning': 'Audit success validates stored evidence consistency; see runtimeStatus separately.', 'passed': all(r['auditPassed'] for r in reports), 'runs': reports}
    (output / 'acceptance.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({'passed': report['passed'], 'runs': [{'run': r['run'], 'runtimeStatus': r['runtimeStatus'], 'auditPassed': r['auditPassed'], 'mainAttempts': r['mainAttempts']} for r in reports]}, indent=2))
    raise SystemExit(0 if report['passed'] else 1)
