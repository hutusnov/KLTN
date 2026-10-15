"""Fresh cluster regressions: all-deny intent, UDP, failed network/listener controls."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys

from netpolguard.documents import load_document

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--context', required=True)
parser.add_argument('--kubeconfig', required=True)
parser.add_argument('--output', required=True)
args = parser.parse_args()
out = Path(args.output).resolve()
out.mkdir(parents=True, exist_ok=False)
kube = ['kubectl', '--kubeconfig', args.kubeconfig, '--context', args.context]
records, checks = [], []


def execute(command, name, timeout=600):
    started = datetime.now(timezone.utc).isoformat()
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding='utf-8', timeout=timeout)
    (out / (name + '.txt')).write_text(result.stdout + result.stderr, encoding='utf-8')
    records.append({'step': name, 'command': command, 'startedAt': started,
                    'finishedAt': datetime.now(timezone.utc).isoformat(), 'exitCode': result.returncode})
    return result.returncode


def probe(name, tam, controls, expected, attempts=3):
    code = execute([sys.executable, '-m', 'netpolguard', 'probe', '--tam', str(tam),
        '--controls', str(controls), '--context', args.context, '--kubeconfig', args.kubeconfig,
        '--output', str(out / name), '--attempts', str(attempts), '--timeout', '1', '--trial-interval', '0.2'], name)
    report = json.loads((out / name / 'report.json').read_text(encoding='utf-8'))
    checks.append({'case': name, 'expectedExitCode': expected, 'actualExitCode': code,
                   'summary': report['summary'], 'passed': code == expected})


try:
    tam = load_document(ROOT / 'examples/runtime/tam.yaml')
    for relation in tam['relations']:
        relation['expected'] = 'deny'
    tam['metadata']['name'] = 's2-all-deny-regression'
    tam_path = out / 'all-deny-tam.json'
    tam_path.write_text(json.dumps(tam, indent=2), encoding='utf-8')
    controls = ROOT / 'examples/runtime/controls.json'
    for fixture in ('app.yaml', 'controls-app.yaml', 'udp-app.yaml'):
        if execute(kube + ['apply', '-f', 'examples/runtime/' + fixture], 'apply-' + fixture):
            raise RuntimeError('Fixture apply failed')
    if execute(kube + ['rollout', 'status', 'deployment', '-n', 'kltn-s2', '--timeout=180s'], 'readiness'):
        raise RuntimeError('Fixture not ready')
    if execute(kube + ['apply', '-f', 'examples/runtime/open.yaml'], 'apply-open'):
        raise RuntimeError('Open policy failed')
    probe('all-deny', tam_path, controls, 1)
    if execute(kube + ['apply', '-f', 'examples/runtime/baseline.yaml'], 'apply-baseline'):
        raise RuntimeError('Baseline policy failed')
    probe('udp', ROOT / 'examples/runtime/udp-tam.yaml', controls, 3)
    bad = deepcopy(load_document(controls))
    bad['ports']['TCP'] = {'allow': 8091, 'deny': 8090}
    bad_path = out / 'failed-network-controls.json'
    bad_path.write_text(json.dumps(bad, indent=2), encoding='utf-8')
    probe('network-control-failure', ROOT / 'examples/runtime/tam.yaml', bad_path, 3, attempts=1)
    bad = deepcopy(load_document(controls))
    bad['listenerSource'] = 'outsider'
    bad_path = out / 'failed-listener-controls.json'
    bad_path.write_text(json.dumps(bad, indent=2), encoding='utf-8')
    probe('listener-control-failure', ROOT / 'examples/runtime/tam.yaml', bad_path, 3, attempts=1)
finally:
    execute(kube + ['apply', '-f', 'examples/runtime/baseline.yaml'], 'restore-baseline')
    execute(kube + ['get', 'pods', '-n', 'kltn-s2', '-o', 'json'], 'pods-after')
    (out / 'verification.json').write_text(json.dumps({'timeUTC': datetime.now(timezone.utc).isoformat(),
        'checks': checks, 'steps': records}, indent=2), encoding='utf-8')
print(json.dumps(checks, indent=2))
sys.exit(0 if len(checks) == 4 and all(c['passed'] for c in checks) else 1)
