"""Frozen three-case diagnostic batch for RQ1/RQ2; preparation is the default."""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import random
import shutil
import sys

from netpolguard.experiments.runner import Experiment, save, validate_bundle
from netpolguard.experiments import runner as experiment_runtime
try:
    from scripts.run_paired_experiment import hashes
except ModuleNotFoundError:
    from run_paired_experiment import hashes

ROOT = Path(__file__).resolve().parents[1]
BATCHES = (
    ('peer-mismatch', 'extra-peer', 'equivalent-peer'),
    ('port-mismatch', 'protocol-mismatch', 'missing-rule'),
    ('extra-open-rule', 'target-mismatch', 'missing-app-policy'),
)
SEED = 20261211


def cohort_schedule():
    rows = []
    for batch in (1, 2, 3):
        for app in ('teastore', 'online-boutique'):
            strategies = ('full-matrix', 'change-aware') if (batch + (app == 'online-boutique')) % 2 else ('change-aware', 'full-matrix')
            rows.extend({'application': app, 'batch': batch, 'strategy': strategy} for strategy in strategies)
    return rows


def measurement_complete(result, cases):
    rows = result.get('cases', [])
    return (result.get('baselineAccepted') is True and result.get('cleanup', {}).get('passed') is True
            and result.get('status') in ('passed', 'incomplete')
            and len(rows) == len(cases) and {r.get('id') for r in rows} == set(cases)
            and all(r.get('baselineBefore', {}).get('qualified') is True
                    and r.get('baselineAfter', {}).get('qualified') is True
                    and r.get('mutation', {}).get('selectedMeasurementComplete') is True for r in rows))


def run_batch(app, strategy, batch, output, *, execute=False, context=None, kubeconfig=None):
    if app not in ('teastore', 'online-boutique') or strategy not in ('full-matrix', 'change-aware'):
        raise ValueError('Unknown application or strategy')
    if type(batch) is not int or batch not in (1, 2, 3):
        raise ValueError('Batch must be 1..3')
    source = ROOT / 'benchmarks/extended-candidates-v2' / app
    data = validate_bundle(source)
    cases = BATCHES[batch - 1]
    if set(cases) - {c['id'] for c in data['cases']}:
        raise ValueError('Missing planned case')
    lock = json.loads((ROOT / 'scripts/teastore-runtime-lock.json').read_text())
    observed = {'python': sys.version, 'platform': sys.platform,
                'packages': {n: importlib.metadata.version(n) for n in ('PyYAML', 'jsonschema')}}
    if execute and (context != 'kind-netpolguard-aws' or not kubeconfig or observed != lock):
        raise ValueError('Explicit disposable context, kubeconfig and matching runtime lock required')
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    frozen = output / 'bundle'
    shutil.copytree(source, frozen)
    # Experiment copies locks from the parent of its bundle into provenance.
    for name in ('source-lock.json', 'image-lock.json'):
        shutil.copyfile(ROOT / 'benchmarks/applications' / app / name, output / name)
    order = [c['id'] for c in data['cases'] if c['id'] in cases]
    random.Random(SEED).shuffle(order)
    manifest = {'application': app, 'strategy': strategy, 'batch': batch, 'caseOrder': order,
                'seed': SEED, 'baselineRepeats': 3, 'attempts': 1, 'probeCpuLimit': '1000m',
                'connectionTimeoutSeconds': 1, 'trialIntervalSeconds': 0.2,
                'readinessTimeoutSeconds': 600, 'bundleHashes': hashes(frozen),
                'environmentLock': lock, 'mainEvaluationEligible': False,
                'independentReview': 'pending', 'plannedMeasurementWindows': 12,
                'interpretation': 'One diagnostic batch, not a repeated performance experiment or independent accuracy evaluation.'}
    manifest['cohortSchedule'] = cohort_schedule()
    manifest['sourceHashes'] = hashes(Path(experiment_runtime.__file__).resolve().parents[1])
    manifest['runnerSha256'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    manifest['provenanceHashes'] = {name: hashlib.sha256((output / name).read_bytes()).hexdigest()
                                  for name in ('source-lock.json', 'image-lock.json')}
    comparison = {k: v for k, v in manifest.items() if k != 'strategy'}
    manifest['comparisonDefinitionSha256'] = hashlib.sha256(json.dumps(comparison, sort_keys=True,
        separators=(',', ':')).encode()).hexdigest()
    save(output / 'batch-manifest.json', manifest)
    if not execute:
        return {'status': 'prepared', 'runtimeExecuted': False}
    result = Experiment(frozen, output / 'experiment', context, kubeconfig, repeats=3, attempts=1,
                        seed=SEED, cases=list(cases), wait_timeout=600, probe_cpu_limit='1000m',
                        strategy=strategy).execute()
    receipt = {'status': 'measured-diagnostic' if measurement_complete(result, cases) else 'incomplete',
               'runtimeExecuted': True, 'mainEvaluationEligible': False,
               'candidateLabelsAgree': all(r.get('labelsAgree') is True for r in result.get('cases', []))
                   if measurement_complete(result, cases) else None,
               'experimentStatus': result['status'], 'cleanup': result.get('cleanup')}
    save(output / 'batch-result.json', receipt)
    return receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--application', required=True, choices=('teastore', 'online-boutique'))
    parser.add_argument('--strategy', required=True, choices=('full-matrix', 'change-aware'))
    parser.add_argument('--batch', required=True, type=int, choices=(1, 2, 3))
    parser.add_argument('--output', required=True)
    parser.add_argument('--execute', action='store_true')
    parser.add_argument('--context')
    parser.add_argument('--kubeconfig')
    args = parser.parse_args()
    result = run_batch(args.application, args.strategy, args.batch, args.output,
                       execute=args.execute, context=args.context, kubeconfig=args.kubeconfig)
    print(json.dumps(result))
    raise SystemExit(0 if result['status'] in ('prepared', 'measured-diagnostic') else 3)
