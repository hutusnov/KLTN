"""Copy a verified-input TeaStore bundle into a new remediation fixture, offline."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re

from netpolguard.experiments.runner import compile_mutant, validate_bundle
from netpolguard.mutations.corpus import apply_mutation, digest
from netpolguard.oam import tam_digest
from netpolguard.tam import validate_tam


def prepare(bundle, namespace, output):
    bundle, output = Path(bundle).resolve(), Path(output).resolve()
    if not re.fullmatch(r'npg-remediation-[a-z0-9]([-a-z0-9]{0,43}[a-z0-9])?', namespace):
        raise ValueError('Expected a DNS-compatible npg-remediation-* namespace')
    if output.exists() or output == bundle or output.is_relative_to(bundle):
        raise ValueError('Use a new output outside the source bundle')
    data = validate_bundle(bundle)
    if data['profile']['name'] != 'teastore':
        raise ValueError('Only the TeaStore fixture is supported')
    old = data['profile']['namespace']
    # Namespace values are explicit fields; selectors, image digests, ports and
    # application configuration must not change during this copy.
    fixture = deepcopy(data)
    for group in ('app', 'baseline', 'control-policies'):
        for obj in fixture[group]['items']:
            obj['metadata']['namespace'] = namespace
    for workload in fixture['tam']['workloads']:
        workload['namespace'] = namespace
    fixture['controls']['sentinel']['namespace'] = namespace
    fixture['profile']['namespace'] = namespace
    fixture['profile']['baselineAccepted'] = False
    for service in fixture['inventory']['services']:
        if service['metadata'].get('namespace') != old:
            raise ValueError('Inventory escapes source namespace')
        service['metadata']['namespace'] = namespace
    if validate_tam(fixture['tam']):
        raise ValueError('Invalid remapped TAM')
    baseline = fixture['baseline']['items']
    for case in fixture['cases']:
        parts = case['mutation']['resource'].split('/')
        if len(parts) != 3 or parts[1] != old:
            raise ValueError('Mutation escapes source namespace')
        parts[1] = namespace
        case['mutation']['resource'] = '/'.join(parts)
        case['baselineSha256'] = digest(baseline)
        case['tamSha256'] = tam_digest(fixture['tam'])
        case['afterSha256'] = digest(apply_mutation(baseline, case['mutation']))
        case['review'] = {'decision': 'pending', 'evaluationEligible': False, 'reviewers': []}
        compile_mutant(baseline, fixture['tam'], case, namespace)
    fixture['namespace'] = {'apiVersion': 'v1', 'kind': 'Namespace', 'metadata': {
        'name': namespace, 'labels': {'netpolguard.io/purpose': 'remediation-sandbox'}}}
    output.mkdir(parents=True, exist_ok=False)
    for name, value in fixture.items():
        (output / (name + '.json')).write_text(json.dumps(value, indent=2), encoding='utf-8')
    receipt = {'runtimeExecuted': False, 'baselineAccepted': False,
               'sourceBundle': str(bundle), 'sourceNamespace': old, 'namespace': namespace,
               'sourceHashes': json.loads((bundle / 'bundle-hashes.json').read_text()),
               'fixtureHashes': {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                                 for p in sorted(output.iterdir())},
               'requiresFreshObservation': True, 'proposalPrepared': False}
    (output / 'preparation.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
    return receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('bundle', 'namespace', 'output'):
        parser.add_argument('--' + name, required=True)
    args = parser.parse_args()
    print(json.dumps(prepare(args.bundle, args.namespace, args.output), indent=2))
