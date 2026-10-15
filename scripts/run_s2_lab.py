"""Run three real cluster cases, preserve failures, restore fixture baseline."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--context', required=True)
parser.add_argument('--kubeconfig', required=True)
parser.add_argument('--output', required=True)
args = parser.parse_args()
out = Path(args.output).resolve()
out.mkdir(parents=True, exist_ok=False)
kube = ['kubectl', '--kubeconfig', args.kubeconfig, '--context', args.context]
records = []

def execute(command, name, timeout=300):
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding='utf-8', timeout=timeout)
    (out / (name + '.txt')).write_text(result.stdout + result.stderr, encoding='utf-8')
    records.append({'step': name, 'exitCode': result.returncode})
    return result.returncode

checks = []
try:
    for name, command in [('versions', kube + ['version', '-o', 'json']),
                          ('nodes', kube + ['get', 'nodes', '-o', 'json']),
                          ('cilium', kube + ['get', 'daemonset', 'cilium', '-n', 'kube-system', '-o', 'json'])]:
        if execute(command, name):
            raise RuntimeError(name + ' failed')
    if execute(kube + ['apply', '-f', 'examples/runtime/app.yaml'], 'apply-app'):
        raise RuntimeError('Fixture apply failed')
    if execute(kube + ['apply', '-f', 'examples/runtime/controls-app.yaml'], 'apply-controls'):
        raise RuntimeError('Control fixture apply failed')
    if execute(kube + ['rollout', 'status', 'deployment', '-n', 'kltn-s2', '--timeout=180s'], 'readiness'):
        raise RuntimeError('Workloads not ready')
    for case, expected in [('baseline', 0), ('blocked', 1), ('open', 1)]:
        if execute(kube + ['apply', '-f', 'examples/runtime/' + case + '.yaml'], 'apply-' + case):
            raise RuntimeError('Policy apply failed')
        code = execute([sys.executable, '-m', 'netpolguard', 'probe', '--tam', 'examples/runtime/tam.yaml',
                        '--context', args.context, '--kubeconfig', args.kubeconfig, '--controls', 'examples/runtime/controls.json', '--output', str(out / case),
                        '--timeout', '1.5', '--attempts', '3', '--trial-interval', '0.2'], 'probe-' + case, 600)
        checks.append({'case': case, 'expectedExitCode': expected, 'actualExitCode': code, 'passed': code == expected})
finally:
    execute(kube + ['apply', '-f', 'examples/runtime/baseline.yaml'], 'restore-baseline')
    execute(kube + ['get', 'pods', '-n', 'kltn-s2', '-o', 'json'], 'pods-after')
    (out / 'verification.json').write_text(json.dumps({'timeUTC': datetime.now(timezone.utc).isoformat(),
        'python': platform.python_version(), 'context': args.context, 'steps': records, 'checks': checks}, indent=2), encoding='utf-8')
print(json.dumps(checks, indent=2))
sys.exit(0 if len(checks) == 3 and all(c['passed'] for c in checks) else 1)
