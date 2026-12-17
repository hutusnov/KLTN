"""Measure the six-relation development fixture in an explicit disposable kind lab."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import time
import uuid
import yaml

from netpolguard.remediation.verify import qualified


def assess(report, fault=False):
    expected = {s + '-to-api' + suffix: 'match'
                for s in ('frontend', 'control', 'outsider') for suffix in ('', '-9090')}
    if fault:
        expected['outsider-to-api'] = 'over-permission'
    rows = report.get('relations', [])
    return (qualified(report) and report.get('summary', {}).get('totalRelations') == 6 and len(rows) == 6
            and report.get('exitCode') == (1 if fault else 0)
            and {r['relationId']: r['classification'] for r in rows} == expected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('context', 'kubeconfig', 'output'):
        parser.add_argument('--' + name, required=True)
    args = parser.parse_args()
    if args.context != 'kind-netpolguard-aws':
        parser.error('This runner is limited to the disposable kind-netpolguard-aws context')
    root = Path(__file__).resolve().parents[1]
    out = Path(args.output).resolve()
    out.mkdir(parents=True, exist_ok=False)
    ns = 'npg-remediation-mp-' + uuid.uuid4().hex[:12]
    kube = ['kubectl', '--context', args.context, '--kubeconfig', args.kubeconfig, '--request-timeout=30s']
    result = {'passed': False, 'namespace': ns, 'namespaceDeleted': False,
              'scope': 'development-case', 'startedAt': datetime.now(timezone.utc).isoformat(), 'commands': []}
    owner_uid = None

    def run(command, name, allowed=(0,), document=None):
        started = time.monotonic()
        response = subprocess.run(command, input=json.dumps(document) if document else None,
                                  capture_output=True, text=True, timeout=900, cwd=root)
        (out / (name + '.txt')).write_text(response.stdout + '\n' + response.stderr, encoding='utf-8')
        result['commands'].append({'step': name, 'exitCode': response.returncode,
                                   'elapsedSeconds': time.monotonic() - started})
        if response.returncode not in allowed:
            raise ValueError(name + ' failed')
        return response.stdout

    fixture = out / 'fixture'
    def probe(name, fault=False):
        run([sys.executable, '-m', 'netpolguard', 'probe', '--tam', str(fixture / 'tam.yaml'),
             '--controls', str(fixture / 'controls.json'), '--context', args.context,
             '--kubeconfig', args.kubeconfig, '--allowed-namespaces', ns,
             '--output', str(out / name)], name, (1,) if fault else (0,))
        report = json.loads((out / name / 'report.json').read_text())
        if not assess(report, fault):
            raise ValueError(name + ': unexpected or incomplete six-relation result')

    try:
        run([sys.executable, str(root / 'scripts/prepare_multiport_fixture.py'),
             '--namespace', ns, '--output', str(fixture)], 'prepare')
        docs = list(yaml.safe_load_all((fixture / 'app.yaml').read_text()))
        namespace = next(d for d in docs if d.get('kind') == 'Namespace')
        created = json.loads(run(kube + ['create', '-f', '-', '-o', 'json'], 'create-namespace', document=namespace))
        owner_uid = created['metadata']['uid']
        app = {'apiVersion': 'v1', 'kind': 'List', 'items': [d for d in docs if d.get('kind') != 'Namespace']}
        run(kube + ['apply', '-f', '-'], 'deploy-app', document=app)
        run(kube + ['apply', '-f', str(fixture / 'controls-app.yaml')], 'deploy-controls')
        run(kube + ['rollout', 'status', 'deployment', '-n', ns, '--timeout=180s'], 'ready')
        run(kube + ['apply', '-f', str(fixture / 'baseline.yaml')], 'baseline-policy')
        probe('baseline')
        result['baselineVerified'] = True
        run(kube + ['apply', '-f', str(fixture / 'open.yaml')], 'fault-policy')
        probe('fault', True)
        run([sys.executable, '-m', 'netpolguard.remediation', 'auto', '--tam', str(fixture / 'tam.yaml'),
             '--oam', str(out / 'fault/oam.json'), '--policy', str(fixture / 'open.yaml'),
             '--relation', 'outsider-to-api', '--output', str(out / 'proposal')], 'propose-rule-first')
        run([sys.executable, '-m', 'netpolguard.remediation', 'verify', '--tam', str(fixture / 'tam.yaml'),
             '--proposal', str(out / 'proposal/proposal.json'), '--controls', str(fixture / 'controls.json'),
             '--context', args.context, '--kubeconfig', args.kubeconfig, '--output', str(out / 'verified')], 'verify')
        verification = json.loads((out / 'verified/verification.json').read_text())
        result['passed'] = verification.get('accepted') is True and verification.get('restored') is True
    except (ValueError, OSError, KeyError, subprocess.TimeoutExpired) as exc:
        result['error'] = str(exc)
    finally:
        if owner_uid:
            try:
                current = json.loads(run(kube + ['get', 'namespace', ns, '-o', 'json'], 'check-namespace-owner'))
                if current['metadata']['uid'] != owner_uid:
                    raise ValueError('Namespace ownership changed; refusing deletion')
                run(kube + ['delete', 'namespace', ns, '--timeout=90s'], 'delete-namespace')
                result['namespaceDeleted'] = True
            except (ValueError, OSError, KeyError, subprocess.TimeoutExpired) as exc:
                result['cleanupError'] = str(exc)
        result['passed'] = result['passed'] and result['namespaceDeleted']
        result['finishedAt'] = datetime.now(timezone.utc).isoformat()
        (out / 'verification.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
