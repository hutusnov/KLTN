"""Historical 2026-10-13 audit; tied to the producer before independent controls.

Use verify_s2_integrated.py for current runtime evidence. Legacy raw samples lack
per-attempt controls and cannot demonstrate current listener qualification.
Synthetic edge cases are NOT cluster runs.
"""
from copy import deepcopy
import json
from pathlib import Path
from unittest.mock import Mock, patch

from netpolguard.diff import compare
from netpolguard.oam import validate_oam
from netpolguard.runtime.runner import run, to_oam

root = Path(__file__).resolve().parents[1]
reference = root.parent / 'KLTN-VIKKO-HUUTU'
result = {'method': 'offline revalidation and synthetic edge cases; no new cluster measurements'}
result['specificationBodyMatchesReference'] = {
    name: (root / 'docs' / name).read_text(encoding='utf-8').split('\n\n', 1)[1]
          == (reference / name).read_text(encoding='utf-8')
    for name in ('tam-v1alpha1.md', 'oam-v1alpha1.md')}
result['savedRuns'] = []
for folder in [root / 'results/s2-runtime-20261013' / c for c in ('baseline', 'blocked', 'open')] + [root / 'results/s2-udp-20261013']:
    tam, oam, report = [json.loads((folder / (n + '.json')).read_text(encoding='utf-8')) for n in ('tam', 'oam', 'report')]
    actual = compare(tam, oam)
    result['savedRuns'].append({'folder': str(folder.relative_to(root)), 'valid': not validate_oam(oam, tam),
                                'sameExitCode': report['exitCode'] == actual['exitCode'],
                                'sameSummary': report['summary'] == actual['summary']})
folder = root / 'results/s2-runtime-20261013/open'
tam, evidence, oam = [json.loads((folder / (n + '.json')).read_text(encoding='utf-8')) for n in ('tam', 'evidence', 'oam')]
for relation in tam['relations']:
    relation['expected'] = 'deny'
adapted = to_oam(tam, evidence, oam['config'])
result['allDenySynthetic'] = {'description': 'Reinterpret successful saved TCP transport under an all-deny synthetic TAM',
    'status': compare(tam, adapted)['status'], 'summary': compare(tam, adapted)['summary'],
    'listenerChecks': sorted({a['checks']['listenerVerified'] for a in adapted['attempts']})}
folder = root / 'results/s2-runtime-20261013/baseline'
tam, evidence = [json.loads((folder / (n + '.json')).read_text(encoding='utf-8')) for n in ('tam', 'evidence')]
evidence['status'] = 'cleanup-failed'
evidence['cleanup'][0]['deleted'] = False
def simulated_backend(*args, **kwargs):
    kwargs['evidence'].update(deepcopy(evidence))
with patch('netpolguard.runtime.runner.dedicated_probe', side_effect=simulated_backend):
    adapted, report, _ = run(tam, Mock(controls=evidence['sourceControls']), 'synthetic', timeout=1.5, trial_interval=0.2)
result['cleanupFailureSynthetic'] = {'runnerExitCode': report['exitCode'], 'offlineDiffExitCode': compare(tam, adapted)['exitCode']}
out = root / 'results/s2-compatibility-review-20261013'
out.mkdir(exist_ok=False)
(out / 'audit.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
print(json.dumps(result, indent=2))
