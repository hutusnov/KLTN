"""Freeze a balanced diagnostic pilot; execute only with an explicit lab context."""
import argparse
import hashlib
import json
from pathlib import Path
import random
import shutil
import sys
import importlib.metadata

from netpolguard.experiments.runner import Experiment, now, save, validate_bundle
from netpolguard.experiments import runner as experiment_runtime


def schedule(pairs, seed):
    if type(pairs) is not int or pairs < 2 or pairs % 2:
        raise ValueError('Use an even number of measured pairs, at least two')
    orders = [('full-matrix', 'change-aware'), ('change-aware', 'full-matrix')] * (pairs // 2)
    random.Random(seed).shuffle(orders)
    return [{'pair': index, 'warmup': index == 0, 'strategies': list(order)}
            for index, order in enumerate([('full-matrix', 'change-aware')] + orders)]


def hashes(root):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and p.suffix != '.pyc'}


def safe_to_continue(result, case):
    rows = result.get('cases', [])
    return (result.get('cleanup', {}).get('passed') is True
            and result.get('baselineAccepted') is True and len(rows) == 1 and rows[0].get('id') == case
            and rows[0].get('baselineBefore', {}).get('qualified') is True
            and rows[0].get('baselineAfter', {}).get('qualified') is True
            and rows[0].get('mutation', {}).get('selectedMeasurementComplete') is True
            and result.get('status') in ('passed', 'incomplete'))


def pilot(bundle, output, case, *, pairs=6, seed=20261130, context=None, kubeconfig=None, execute=False, pair_index=None, environment_lock=None):
    bundle, output = Path(bundle).resolve(), Path(output).resolve()
    data = validate_bundle(bundle)
    if case not in {c['id'] for c in data['cases']}:
        raise ValueError('Unknown mutation case')
    order = schedule(pairs, seed)
    if pair_index is not None and (type(pair_index) is not int or not 0 <= pair_index <= pairs):
        raise ValueError('Pair index must identify a pair in the frozen schedule (0 is warmup)')
    execution_order = order if pair_index is None else [order[pair_index]]
    if execute and (not context or not kubeconfig):
        raise ValueError('Explicit context and kubeconfig required')
    expected_environment = None
    if environment_lock is not None:
        expected_environment = json.loads(Path(environment_lock).read_text(encoding='utf-8'))
        observed = {'python': sys.version, 'platform': sys.platform,
                    'packages': {name: importlib.metadata.version(name) for name in ('PyYAML', 'jsonschema')}}
        if set(expected_environment) != set(observed):
            raise ValueError('Environment lock must specify python, platform and packages')
        if execute and expected_environment != observed:
            raise ValueError('Runtime differs from environment lock; no experiment started')
    output.mkdir(parents=True, exist_ok=False)
    frozen = output / 'bundle'
    shutil.copytree(bundle, frozen)
    # Match the package actually imported and copied by Experiment, including wheel installs.
    source = Path(experiment_runtime.__file__).resolve().parents[1]
    manifest = {'createdAt': now(), 'case': case, 'seed': seed, 'schedule': order,
                'executionPairs': [p['pair'] for p in execution_order],
                'bundleHashes': hashes(frozen), 'sourceHashes': hashes(source),
                'sourceOrigin': 'imported-netpolguard-package',
                'baselineRepeats': 3, 'attempts': 1, 'probeCpuLimit': '1000m',
                'context': context, 'mainEvaluationEligible': False}
    if expected_environment is not None:
        manifest['environmentLock'] = expected_environment
    definition = {k: v for k, v in manifest.items() if k not in ('createdAt', 'executionPairs', 'context')}
    manifest['definitionSha256'] = hashlib.sha256(json.dumps(definition, sort_keys=True,
                                                            separators=(',', ':')).encode()).hexdigest()
    save(output / 'manifest.json', manifest)
    if not execute:
        return {'status': 'prepared', 'runtimeExecuted': False}
    results = {'status': 'running', 'startedAt': now(), 'runs': [], 'mainEvaluationEligible': False}
    try:
        for pair in execution_order:
            for strategy in pair['strategies']:
                if hashes(frozen) != manifest['bundleHashes'] or hashes(source) != manifest['sourceHashes']:
                    raise ValueError('Frozen inputs or source changed; stop pilot')
                folder = output / ('pair-%02d' % pair['pair']) / strategy
                result = Experiment(frozen, folder, context, kubeconfig, repeats=3, attempts=1,
                                    seed=seed, cases=[case], wait_timeout=600,
                                    probe_cpu_limit='1000m', strategy=strategy).execute()
                results['runs'].append({'pair': pair['pair'], 'warmup': pair['warmup'],
                    'strategy': strategy, 'artifact': folder.relative_to(output).as_posix(),
                    'status': result['status'], 'measurementUsable': safe_to_continue(result, case)})
                save(output / 'progress.json', results)
                if not safe_to_continue(result, case):
                    raise ValueError('Measurement, baseline restoration or cleanup failed; no next run')
        results['status'] = 'measured-diagnostic' if pair_index is None else 'measured-pair-diagnostic'
    except (Exception, KeyboardInterrupt) as exc:
        results.update(status='incomplete', error=type(exc).__name__ + ': ' + str(exc))
    finally:
        results['finishedAt'] = now()
        save(output / 'pilot.json', results)
    return results


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('bundle', 'output', 'case'):
        parser.add_argument('--' + name, required=True)
    parser.add_argument('--pairs', type=int, default=6)
    parser.add_argument('--seed', type=int, default=20261130)
    parser.add_argument('--pair-index', type=int, help='Execute one scheduled pair; 0 is warmup, original order is preserved')
    parser.add_argument('--context')
    parser.add_argument('--kubeconfig')
    parser.add_argument('--execute', action='store_true')
    parser.add_argument('--environment-lock')
    args = vars(parser.parse_args())
    result = pilot(**args)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result['status'] in ('prepared', 'measured-diagnostic', 'measured-pair-diagnostic') else 3)
