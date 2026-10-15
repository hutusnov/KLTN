"""Save reproducible local tests, runtime audit and source provenance."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys

from netpolguard.diff import compare
from netpolguard.oam import validate_oam
from netpolguard.tam import load_tam

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--output', required=True)
parser.add_argument('--runtime', required=True)
parser.add_argument('--source', help='Optional reference repo for import hashes')
parser.add_argument('--udp')
args = parser.parse_args()
out = Path(args.output).resolve()
out.mkdir(parents=True, exist_ok=False)

def write(name, value):
    (out / name).write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')

test = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'],
                      cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
(out / 'tests.txt').write_text(test.stdout + test.stderr, encoding='utf-8')
summary = []
cases = [(Path(args.runtime) / name, name, code) for name, code in [('baseline', 0), ('blocked', 1), ('open', 1)]]
if args.udp:
    cases.append((Path(args.udp), 'udp', 3))
for folder, case, code in cases:
    tam = load_tam(folder / 'tam.json')
    oam = json.loads((folder / 'oam.json').read_text(encoding='utf-8'))
    ev = json.loads((folder / 'evidence.json').read_text(encoding='utf-8'))
    saved_report = json.loads((folder / 'report.json').read_text(encoding='utf-8'))
    report = compare(tam, oam)
    validation = [i.to_dict() for i in validate_oam(oam, tam)]
    cleanup = bool(ev['cleanup']) and all(r['deleted'] for r in ev['cleanup'])
    stable = bool(ev['barrierBefore']) and ev['barrierBefore'] == ev['barrierAfter']
    expected_labels = {'baseline': {'match': 3}, 'blocked': {'under-permission': 1, 'match': 2},
                       'open': {'over-permission': 1, 'match': 2}, 'udp': {'match': 2, 'inconclusive': 1}}[case]
    passed = (not validation and report['exitCode'] == code and cleanup and stable
              and saved_report['summary'] == report['summary'] and ev['status'] == 'complete'
              and all(report['summary'][k] == v for k, v in expected_labels.items()))
    summary.append({'case': case, 'artifact': str(folder.relative_to(ROOT)) if folder.is_absolute() else str(folder),
                    'startedAt': ev['runStartedAt'], 'runtimeStatus': ev['status'], 'exitCode': report['exitCode'],
                    'summary': report['summary'], 'rawSamples': len(ev['samples']),
                    'hubblePolicyDeniedSamples': sum(s['outcome'] == 'policy-denied' for s in ev['samples']),
                    'config': ev['effectiveConfig'], 'waits': ev['waits'], 'durationSeconds': ev['totalDurationSeconds'],
                    'cleanupOK': cleanup, 'barrierStable': stable, 'oamIssues': validation, 'passed': passed})
write('runtime-summary.json', summary)

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

provenance = {'origin': args.source, 'files': []}
if args.source:
    source = Path(args.source)
    mappings = [(source / 'netpolguard' / name, ROOT / 'src/netpolguard/runtime' / name) for name in ('core.py', 'dedicated.py', 'probe.py')]
    mappings += [(p, ROOT / 'docs/evidence' / p.relative_to(source / 'docs/evidence'))
                 for p in (source / 'docs/evidence').rglob('*') if p.is_file() and p.name != 'desktop.ini']
    for original, target in mappings:
        provenance['files'].append({'source': str(original.relative_to(source)), 'target': str(target.relative_to(ROOT)),
            'sourceSha256': digest(original), 'targetSha256': digest(target), 'identical': digest(original) == digest(target)})
write('provenance.json', provenance)
hashes = {str(p.relative_to(ROOT)): digest(p) for base in ('src', 'tests', 'examples/runtime', 'scripts')
          for p in (ROOT / base).rglob('*') if p.is_file() and p.suffix in ('.py', '.json', '.yaml', '.ps1') and '__pycache__' not in p.parts}
write('code-hashes.json', hashes)
verification = {'dateLocal': '2026-10-13', 'timeUTC': datetime.now(timezone.utc).isoformat(),
                'python': platform.python_version(), 'executable': sys.executable,
                'unitTestsExitCode': test.returncode, 'runtimeAllChecksPassed': all(s['passed'] for s in summary),
                'commands': {'tests': 'python -m unittest discover -s tests -v', 'verification': sys.argv}}
write('verification.json', verification)
print(json.dumps(verification, indent=2))
sys.exit(0 if test.returncode == 0 and verification['runtimeAllChecksPassed'] else 1)
