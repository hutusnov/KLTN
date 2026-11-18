"""Run two real remediation cases on an explicitly selected disposable cluster."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from run_s2_lab import assess_case


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('context', 'kubeconfig', 'output'):
        parser.add_argument('--' + name, required=True)
    args = parser.parse_args()
    out = Path(args.output).resolve()
    out.mkdir(parents=True, exist_ok=False)
    kube = ['kubectl', '--context', args.context, '--kubeconfig', args.kubeconfig, '--request-timeout=30s']
    fixture = out / 'fixture'
    report = {'passed': False, 'cases': [], 'namespaceDeleted': False}
    def run(command, name, allowed=(0,)):
        p = subprocess.run(command, capture_output=True, text=True, timeout=900)
        (out / (name + '.txt')).write_text(p.stdout + p.stderr, encoding='utf-8')
        if p.returncode not in allowed:
            raise RuntimeError(name + ' failed: ' + str(p.returncode))
        return p.returncode
    try:
        run([sys.executable, 'scripts/prepare_remediation_fixture.py', '--namespace',
             'npg-remediation-runtime', '--output', str(fixture)], 'prepare')
        for name in ('app.yaml', 'controls-app.yaml'):
            run(kube + ['apply', '-f', str(fixture / name)], 'apply-' + name)
        run(kube + ['rollout', 'status', 'deployment', '-n', 'npg-remediation-runtime', '--timeout=180s'], 'ready')
        common = ['--tam', str(fixture / 'tam.yaml')]
        runtime = ['--context', args.context, '--kubeconfig', args.kubeconfig,
                   '--controls', str(fixture / 'controls.json')]
        for case, relation in (('blocked', 'frontend-to-api'), ('open', 'outsider-to-api')):
            run(kube + ['apply', '-f', str(fixture / (case + '.yaml'))], 'apply-' + case)
            observed = out / (case + '-observed')
            code = run([sys.executable, '-m', 'netpolguard', 'probe'] + common + runtime +
                       ['--strategy', 'full-matrix', '--attempts', '3', '--output', str(observed)],
                       'observe-' + case, (1,))
            if not assess_case(case, code, observed / 'report.json')['passed']:
                raise RuntimeError('Unexpected initial drift: ' + case)
            proposal = out / (case + '-proposal')
            run([sys.executable, '-m', 'netpolguard.remediation', 'rule'] + common +
                ['--oam', str(observed / 'oam.json'), '--policy', str(fixture / (case + '.yaml')),
                 '--relation', relation, '--output', str(proposal)], 'propose-' + case)
            verified = out / (case + '-verified')
            run([sys.executable, '-m', 'netpolguard.remediation', 'verify'] + common + runtime +
                ['--proposal', str(proposal / 'proposal.json'), '--output', str(verified)], 'verify-' + case)
            result = json.loads((verified / 'verification.json').read_text())
            report['cases'].append({'case': case, 'accepted': result['accepted'], 'restored': result['restored']})
        report['passed'] = len(report['cases']) == 2 and all(c['accepted'] and c['restored'] for c in report['cases'])
    except (RuntimeError, OSError, ValueError, subprocess.TimeoutExpired) as exc:
        report['error'] = str(exc)
    finally:
        try:
            run(kube + ['delete', 'namespace', 'npg-remediation-runtime', '--ignore-not-found', '--timeout=90s'], 'delete-namespace')
            report['namespaceDeleted'] = True
        except (RuntimeError, OSError, subprocess.TimeoutExpired) as exc:
            report['cleanupError'] = str(exc)
        report['passed'] = report['passed'] and report['namespaceDeleted']
        (out / 'verification.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
