"""Assemble separate paired-run exports without overwriting source evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

try:
    from scripts.run_paired_experiment import hashes
except ModuleNotFoundError:
    from run_paired_experiment import hashes


def definition(manifest):
    data = {k: v for k, v in manifest.items()
            if k not in ('createdAt', 'executionPairs', 'context', 'definitionSha256')}
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def runtime_environment_review(sources):
    records, missing = [], []
    for root, manifest in sources:
        for pair in manifest['executionPairs']:
            for strategy in ('full-matrix', 'change-aware'):
                folder = root / ('pair-%02d' % pair) / strategy
                path = folder / 'environment.json'
                checksums = folder / 'artifact-hashes.json'
                label = {'pair': pair, 'strategy': strategy, 'source': str(path)}
                if not path.is_file() or not checksums.is_file():
                    missing.append(label)
                    continue
                raw = path.read_bytes()
                digest = hashlib.sha256(raw).hexdigest()
                if json.loads(checksums.read_text()).get('environment.json') != digest:
                    raise ValueError('Runtime environment checksum mismatch: ' + str(path))
                environment = json.loads(raw)
                if not isinstance(environment, dict) or not all(
                        key in environment for key in ('python', 'platform', 'packages', 'runtimeApi', 'contract')):
                    raise ValueError('Incomplete runtime environment: ' + str(path))
                records.append(dict(label, sha256=digest, environment=environment))
    same = bool(records) and not missing and all(
        row['environment'] == records[0]['environment'] for row in records)
    return {'status': 'incomplete' if missing or not records else 'matching-records' if same else 'different-records',
            'records': records, 'missing': missing, 'equivalenceProven': False,
            'scope': 'Python runtime and libraries only; excludes host contention and cluster configuration'}


def merge(inputs, output):
    output = Path(output).resolve()
    sources, assigned = [], set()
    expected = None
    for value in inputs:
        root = Path(value).resolve()
        manifest = json.loads((root / 'manifest.json').read_text(encoding='utf-8-sig'))
        digest = definition(manifest)
        if digest != manifest.get('definitionSha256') or (expected is not None and digest != expected):
            raise ValueError('Different or altered experiment definition')
        expected = digest
        if hashes(root / 'bundle') != manifest['bundleHashes']:
            raise ValueError('Frozen bundle differs from manifest')
        indices = manifest['executionPairs']
        known = {row['pair'] for row in manifest['schedule']}
        if not indices or len(set(indices)) != len(indices) or not set(indices) <= known or assigned.intersection(indices):
            raise ValueError('Unknown or duplicated pair')
        for index in indices:
            if type(index) is not int or not (root / ('pair-%02d' % index)).is_dir():
                raise ValueError('Pair evidence directory missing')
        if output == root or output.is_relative_to(root):
            raise ValueError('Output must stay outside source evidence')
        assigned.update(indices)
        sources.append((root, manifest))
    if not sources:
        raise ValueError('No evidence inputs')
    environment_review = runtime_environment_review(sources)
    output.mkdir(parents=True, exist_ok=False)
    shutil.copytree(sources[0][0] / 'bundle', output / 'bundle')
    combined = dict(sources[0][1], executionPairs=sorted(assigned), context=None)
    (output / 'manifest.json').write_text(json.dumps(combined, indent=2), encoding='utf-8')
    provenance = []
    for index, (root, manifest) in enumerate(sources):
        provenance.append({'source': str(root), 'executionPairs': manifest['executionPairs'],
                           'context': manifest.get('context'), 'createdAt': manifest['createdAt'],
                           'manifestSha256': hashlib.sha256((root / 'manifest.json').read_bytes()).hexdigest()})
        for pair in manifest['executionPairs']:
            name = 'pair-%02d' % pair
            shutil.copytree(root / name, output / name)
        receipts = output / 'source-receipts' / str(index)
        receipts.mkdir(parents=True)
        for name in ('manifest.json', 'pilot.json', 'progress.json'):
            if (root / name).is_file():
                shutil.copyfile(root / name, receipts / name)
    receipt = {'definitionSha256': expected, 'sources': provenance,
               'runtimeEnvironmentReview': environment_review,
               'environmentEquivalenceVerified': False, 'runtimeExecutedByMerge': False}
    (output / 'merge.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
    return receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', action='append', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    merge(args.input, args.output)
