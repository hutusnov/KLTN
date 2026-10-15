"""Audit fresh runtime artifacts, replay comparator, and save final unit-test evidence."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from netpolguard.diff import compare
from netpolguard.oam import validate_oam
from netpolguard.runtime.controls import qualified

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--runtime', type=Path, required=True)
parser.add_argument('--edges', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
args.output.mkdir(parents=True, exist_ok=False)


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(name, value):
    (args.output / name).write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')


cases = [(args.runtime / name, counts, code) for name, counts, code in (
    ('baseline', {'match': 3}, 0), ('blocked', {'match': 2, 'under-permission': 1}, 1),
    ('open', {'match': 2, 'over-permission': 1}, 1))]
cases += [(args.edges / name, counts, code) for name, counts, code in (
    ('all-deny', {'over-permission': 3}, 1), ('udp', {'match': 2, 'inconclusive': 1}, 3),
    ('network-control-failure', {'inconclusive': 3}, 3), ('listener-control-failure', {'inconclusive': 3}, 3))]
summary = []
for folder, counts, code in cases:
    tam, oam, saved, ev = (read(folder / (name + '.json')) for name in ('tam', 'oam', 'report', 'evidence'))
    replay = compare(tam, oam)
    checks = {
        'oamValid': not validate_oam(oam, tam),
        'comparatorReplaysExactly': {k: saved.get(k) for k in replay} == replay,
        'expectedConnectivity': replay['exitCode'] == code and all(replay['summary'][k] == v for k, v in counts.items()),
        'expectedProcessExit': saved['orchestration']['exitCode'] == code,
        'cleanup': bool(ev['cleanup']) and all(c['deleted'] for c in ev['cleanup']),
        'stableBarrier': bool(ev.get('barrierBefore')) and ev['barrierBefore'] == ev.get('barrierAfter'),
        'lifecycleComplete': ev['status'] == 'complete',
        'identitySafety': all(ev.get(k) and all(not r['readyServiceMember'] and r['sameLabelsNamespaceNode'] for r in ev[k])
                              for k in ('identitySafetyBefore', 'identitySafetyAfter')),
        'sentinelInventory': bool(ev.get('controlInventory')),
        'boundControls': len(ev['sourceControls']) == len(ev['samples']) and all(s.get('controlEvidence') for s in ev['samples']),
        'allAttemptsCaptured': len(ev['samples']) == len(oam['attempts']) == len(oam['plan']) * oam['config']['attempts'],
    }
    qualifications = [qualified(s) for s in ev['samples']]
    if folder.name == 'network-control-failure':
        checks['controlsExpected'] = all(listener and not network for listener, network in qualifications)
    elif folder.name == 'listener-control-failure':
        checks['controlsExpected'] = all(not listener and network for listener, network in qualifications)
    else:
        checks['controlsExpected'] = all(listener and network for listener, network in qualifications)
    summary.append({'case': folder.name, 'artifact': str(folder), 'checks': checks, 'passed': all(checks.values()),
        'startedAt': ev['runStartedAt'], 'samples': len(ev['samples']), 'controlSockets': sum(
            len(s.get('controlEvidence', {}).get(phase, [])) for s in ev['samples'] for phase in ('before', 'after')),
        'summary': replay['summary'], 'exitCode': code, 'durationSeconds': ev['totalDurationSeconds']})
write('runtime-summary.json', summary)
test = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'], cwd=ROOT,
                      capture_output=True, text=True, encoding='utf-8')
(args.output / 'tests.txt').write_text(test.stdout + test.stderr, encoding='utf-8')
hashes = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
    for directory in ('src', 'tests', 'scripts', 'examples/runtime') for p in (ROOT / directory).rglob('*')
    if p.is_file() and p.suffix in ('.py', '.json', '.yaml') and '__pycache__' not in p.parts}
write('code-hashes.json', hashes)
evidence_hashes = {str(p): hashlib.sha256(p.read_bytes()).hexdigest()
    for root in (args.runtime, args.edges) for p in root.rglob('*') if p.is_file()}
write('artifact-hashes.json', evidence_hashes)
git = subprocess.run(['git', 'diff', '--no-ext-diff'], cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
(args.output / 'tracked-changes.diff').write_text(git.stdout, encoding='utf-8')
result = {'timeUTC': datetime.now(timezone.utc).isoformat(), 'unitTestsExitCode': test.returncode,
          'runtimeAllChecksPassed': all(r['passed'] for r in summary), 'runtimeCases': len(summary),
          'runtimeSamples': sum(r['samples'] for r in summary), 'controlSockets': sum(r['controlSockets'] for r in summary),
          'commands': {'verification': sys.argv, 'tests': 'python -m unittest discover -s tests -v'},
          'scope': 'Single-node Docker Desktop kind/Cilium integration, not research benchmark validation.'}
write('verification.json', result)
print(json.dumps(result, indent=2))
sys.exit(0 if test.returncode == 0 and result['runtimeAllChecksPassed'] else 1)
