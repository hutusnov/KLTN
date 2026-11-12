"""Read-only infrastructure checks; never imply policy enforcement is verified."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess


def assess(version, nodes, cilium):
    checks = []
    def check(name, ok):
        checks.append({'name': name, 'passed': bool(ok)})
    server = version.get('serverVersion', {}).get('gitVersion')
    check('server-version-readable', server)
    inventory = nodes.get('items', [])
    check('nodes-present', inventory)
    for node in inventory:
        conditions = node.get('status', {}).get('conditions', [])
        check('node-ready:' + node.get('metadata', {}).get('name', '?'),
              any(c.get('type') == 'Ready' and c.get('status') == 'True' for c in conditions))
    status, meta = cilium.get('status', {}), cilium.get('metadata', {})
    desired = status.get('desiredNumberScheduled', 0)
    check('cilium-rollout-ready', desired > 0 and
          status.get('observedGeneration', 0) >= meta.get('generation', 1) and
          all(status.get(k, 0) == desired for k in ('currentNumberScheduled', 'updatedNumberScheduled', 'numberReady', 'numberAvailable')) and
          status.get('numberUnavailable', 0) == 0 and status.get('numberMisscheduled', 0) == 0)
    return {'status': 'ready-for-next-check' if all(c['passed'] for c in checks) else 'blocked',
            'exitCode': 0 if all(c['passed'] for c in checks) else 3,
            'checks': checks, 'kubernetesVersion': server,
            'ciliumImages': [c.get('image') for c in cilium.get('spec', {}).get('template', {}).get('spec', {}).get('containers', [])],
            'nodes': [{'name': n.get('metadata', {}).get('name'),
                       'allocatable': n.get('status', {}).get('allocatable', {}),
                       'capacity': n.get('status', {}).get('capacity', {}),
                       'nodeInfo': n.get('status', {}).get('nodeInfo', {})} for n in inventory],
            'scope': 'read-only-infrastructure', 'runtimeProbesExecuted': False,
            'limitations': ['Does not validate RBAC for probe creation/exec/cleanup.',
                            'Does not verify NetworkPolicy enforcement, Cilium revision or application readiness.',
                            'Does not establish sufficient resources for Train Ticket.']}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--context', required=True)
    parser.add_argument('--kubeconfig')
    parser.add_argument('--output', required=True, help='New directory; existing paths are refused')
    args = parser.parse_args(argv)
    if not args.context.strip():
        parser.error('context must be non-empty')
    out = Path(args.output)
    try:
        out.mkdir(parents=True, exist_ok=False)
    except OSError:
        print(json.dumps({'status': 'invalid', 'exitCode': 2, 'message': 'Output must be a writable new directory.'}))
        return 2
    prefix = ['kubectl', '--context', args.context, '--request-timeout=15s']
    if args.kubeconfig:
        prefix += ['--kubeconfig', args.kubeconfig]
    data, commands = {}, []
    for name, command in [('version', ['version', '-o', 'json']),
                           ('nodes', ['get', 'nodes', '-o', 'json']),
                           ('cilium', ['get', 'daemonset', 'cilium', '-n', 'kube-system', '-o', 'json'])]:
        try:
            run = subprocess.run(prefix + command, capture_output=True, text=True, encoding='utf-8', timeout=25)
            commands.append({'check': name, 'exitCode': run.returncode})
            if run.returncode:
                raise ValueError('kubectl command failed')
            value = json.loads(run.stdout)
            if not isinstance(value, dict):
                raise ValueError('Expected JSON object')
            data[name] = value
            (out / (name + '.json')).write_text(json.dumps(value, indent=2), encoding='utf-8')
        except (OSError, ValueError, subprocess.TimeoutExpired):
            report = {'status': 'blocked', 'exitCode': 3, 'failedCheck': name,
                      'scope': 'read-only-infrastructure', 'runtimeProbesExecuted': False,
                      'message': 'Cannot collect infrastructure data; check context, access, API reachability and kubectl.'}
            break
    else:
        report = assess(data['version'], data['nodes'], data['cilium'])
    report.update(context=args.context, createdAt=datetime.now(timezone.utc).isoformat(), commands=commands)
    (out / 'preflight.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))
    return report['exitCode']


if __name__ == '__main__':
    raise SystemExit(main())
