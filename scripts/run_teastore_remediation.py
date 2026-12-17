"""Verify one TeaStore development-case patch in an owned disposable namespace."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import uuid

from netpolguard.experiments.runner import compile_mutant
from netpolguard.mutations.corpus import resource_key
from netpolguard.remediation.verify import qualified


def assess(report, labels):
    rows = report.get('relations', [])
    drift = any(value != 'match' for value in labels.values())
    return (bool(labels) and qualified(report)
            and report.get('exitCode') == int(drift)
            and report.get('summary', {}).get('totalRelations') == len(labels)
            and len(rows) == len(labels)
            and {r['relationId']: r['classification'] for r in rows} == labels)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('context', 'kubeconfig', 'output', 'bundle'):
        parser.add_argument('--' + name, required=True)
    parser.add_argument('--probe-cpu-limit', choices=('100m', '500m', '1000m'), default='1000m')
    parser.add_argument('--case', required=True, choices=['peer-mismatch', 'extra-peer'])
    args = parser.parse_args(argv)
    if args.context != 'kind-netpolguard-aws':
        parser.error('Requires the disposable kind-netpolguard-aws context')
    root = Path(__file__).resolve().parents[1]
    out = Path(args.output).resolve()
    bundle = Path(args.bundle).resolve()
    if out == bundle or out.is_relative_to(bundle):
        parser.error('Output must stay outside the source bundle')
    out.mkdir(parents=True, exist_ok=False)
    ns = 'npg-remediation-ts-' + uuid.uuid4().hex[:12]
    fixture = out / 'fixture'
    kube = ['kubectl', '--context', args.context, '--kubeconfig', args.kubeconfig, '--request-timeout=30s']
    result = {'passed': False, 'case': args.case, 'namespace': ns, 'namespaceDeleted': False,
              'probeCpuLimit': args.probe_cpu_limit, 'scope': 'development-case', 'mainEvaluationEligible': False,
              'startedAt': datetime.now(timezone.utc).isoformat(), 'commands': []}
    owner_uid = None

    def run(command, name, allowed=(0,), document=None, timeout=900):
        started = time.monotonic()
        cpu_start = os.times() if sys.platform.startswith('linux') else None
        try:
            response = subprocess.run(command, input=json.dumps(document) if document else None,
                                      capture_output=True, text=True, timeout=timeout, cwd=root)
            code, stdout, stderr = response.returncode, response.stdout, response.stderr
        except (OSError, subprocess.TimeoutExpired) as exc:
            code, stdout, stderr = 124, '', str(exc)
        cpu_end = os.times() if cpu_start is not None else None
        usage = {'scope': 'reaped-child-processes',
                 'excludes': ['parent runner', 'remote probe Pods', 'application Pods', 'cluster services'],
                 'cpuUserSeconds': None, 'cpuSystemSeconds': None,
                 'available': cpu_start is not None,
                 'memoryMeasured': False}
        if cpu_start is not None:
            usage.update(cpuUserSeconds=cpu_end.children_user - cpu_start.children_user,
                         cpuSystemSeconds=cpu_end.children_system - cpu_start.children_system)
        else:
            usage['unavailableReason'] = 'Child CPU accounting is enabled only on Linux'
        (out / (name + '.txt')).write_text(stdout + '\n' + stderr, encoding='utf-8')
        result['commands'].append({'step': name, 'argv': command, 'exitCode': code,
                                   'elapsedSeconds': time.monotonic() - started, 'timeoutSeconds': timeout,
                                   'childProcessResources': usage})
        (out / 'progress.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
        if code not in allowed:
            raise ValueError(name + ' failed')
        return stdout

    read = lambda p: json.loads(p.read_text(encoding='utf-8'))
    common = ['--tam', str(fixture / 'tam.json')]
    runtime = ['--controls', str(fixture / 'controls.json'), '--context', args.context,
               '--kubeconfig', args.kubeconfig, '--probe-cpu-limit', args.probe_cpu_limit]

    def probe(name, labels):
        run([sys.executable, '-m', 'netpolguard', 'probe'] + common + runtime +
            ['--strategy', 'full-matrix', '--attempts', '3', '--allowed-namespaces', ns,
             '--output', str(out / name)], name, (int(any(v != 'match' for v in labels.values())),))
        if not assess(read(out / name / 'report.json'), labels):
            raise ValueError(name + ': incomplete or unexpected observation')

    try:
        run([sys.executable, str(root / 'scripts/prepare_teastore_remediation.py'), '--bundle',
             str(bundle), '--namespace', ns, '--output', str(fixture)], 'prepare')
        tam = read(fixture / 'tam.json')
        case = next(c for c in read(fixture / 'cases.json') if c['id'] == args.case)
        targets = case['expected']['affectedRelationIds']
        if len(targets) != 1:
            raise ValueError('This diagnostic runner requires one declared target relation')
        mutant = compile_mutant(read(fixture / 'baseline.json')['items'], tam, case, ns)
        target_policy = next(p for p in mutant if resource_key(p) == case['mutation']['resource'])
        (out / 'fault-policy.json').write_text(json.dumps(target_policy, indent=2), encoding='utf-8')
        created = json.loads(run(kube + ['create', '-f', '-', '-o', 'json'], 'create-namespace',
                                 document=read(fixture / 'namespace.json')))
        owner_uid = created['metadata']['uid']
        for name in ('app', 'control-policies', 'baseline'):
            run(kube + ['apply', '-f', str(fixture / (name + '.json'))], 'deploy-' + name)
        run(kube + ['rollout', 'status', 'deployment', '-n', ns, '--timeout=600s'], 'ready')
        run(kube + ['get', 'nodes', '-o', 'json'], 'nodes')
        run(kube + ['get', 'pods', '-A', '-o', 'json'], 'cluster-pods-before-probing')
        run(kube + ['get', 'daemonsets,deployments', '-n', 'kube-system', '-o', 'json'], 'cluster-components')
        run(kube + ['get', 'pods,deployments,services', '-n', ns, '-o', 'json'], 'inventory')
        probe('baseline', {r['id']: 'match' for r in tam['relations']})
        result['baselineVerified'] = True
        run(kube + ['apply', '-f', str(out / 'fault-policy.json')], 'apply-fault')
        probe('fault', case['expected']['labels'])
        run([sys.executable, '-m', 'netpolguard.remediation', 'auto'] + common +
            ['--oam', str(out / 'fault/oam.json'), '--policy', str(out / 'fault-policy.json'),
             '--relation', targets[0], '--output', str(out / 'proposal')], 'propose-rule-first')
        run([sys.executable, '-m', 'netpolguard.remediation', 'verify'] + common + runtime +
            ['--proposal', str(out / 'proposal/proposal.json'), '--output', str(out / 'verified')], 'verify', timeout=2100)
        verification = read(out / 'verified/verification.json')
        result['passed'] = verification.get('accepted') is True and verification.get('restored') is True
    except (ValueError, OSError, KeyError, StopIteration, subprocess.TimeoutExpired) as exc:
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
