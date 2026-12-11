"""Build a version-bound candidate manifest; no OAM synthesis or runtime calls."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src'))
from netpolguard.mutations.corpus import apply_mutation, resource_key
from netpolguard.remediation.core import policy


def build():
    cases = []
    hashes = {}
    for app in ('teastore', 'online-boutique'):
        folder = ROOT / 'benchmarks/extended-candidates-v2' / app
        source = json.loads((folder / 'cases.json').read_text())
        baseline = json.loads((folder / 'baseline.json').read_text())
        for name in ('cases.json', 'tam.json', 'baseline.json', 'app.json', 'controls.json', 'control-policies.json'):
            path = folder / name
            hashes[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
        for mutation in ('peer-mismatch', 'port-mismatch', 'protocol-mismatch', 'missing-rule', 'extra-peer', 'extra-open-rule'):
            original = next(c for c in source if c['id'] == mutation)
            mutated = apply_mutation(baseline['items'], original['mutation'])
            docs = mutated['items'] if isinstance(mutated, dict) else mutated
            target = next(d for d in docs if resource_key(d) == original['mutation']['resource'])
            try:
                policy(target)
                supported, reason = True, None
            except ValueError as exc:
                supported, reason = False, str(exc)
            cases.append({'id': app + '-' + mutation, 'application': app, 'mutation': mutation,
                'sourceCaseFile': (folder / 'cases.json').relative_to(ROOT).as_posix(),
                'sourceCaseId': original['id'], 'expectedCandidate': original['expected'],
                'policySubsetSupported': supported, 'unsupportedReason': reason,
                'ruleApplicability': 'requires real OAM and exact target checks' if supported else 'unsupported-policy-subset',
                'reviewStatus': 'pending-independent-review', 'baselineVerified': False,
                'split': 'diagnostic-candidate', 'runtimeExecuted': False})
    return {'schemaVersion': 'research-remediation-cohort-v1', 'createdAt': datetime.now(timezone.utc).isoformat(),
        'sourceCommit': subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip(),
        'status': 'candidate-not-frozen', 'inputSha256': hashes, 'cases': cases,
        'attempts': [{'id': c['id'] + '-' + method, 'caseId': c['id'], 'method': method,
            'evidenceKind': 'planned', 'independentReview': False,
            'verificationDir': 'results/s7-s8-unexecuted/' + c['id'] + '/' + method + '/verified'}
            for c in cases for method in ('rule-based', 'model-import')]}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    result = build()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps({'cases': len(result['cases']), 'policySubsetSupported':
        sum(c['policySubsetSupported'] for c in result['cases']), 'runtimeExecuted': False}))
