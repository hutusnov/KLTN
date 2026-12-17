"""Build a new diagnostic cohort; never recreate or overwrite historical evidence."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path

from netpolguard.experiments.runner import validate_bundle
from netpolguard.mutations.corpus import apply_mutation, digest, resource_key
from netpolguard.mutations.model import evaluate


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def reference_labels(data, policies):
    # One controller-template Pod per workload: a static model, not live inventory.
    tam = deepcopy(data['tam'])
    ns = data['profile']['namespace']
    docs = [{'kind': 'Namespace', 'metadata': {'name': ns, 'labels': {}}}]
    deployments = {o['metadata']['name']: o for o in data['app']['items'] if o['kind'] == 'Deployment'}
    for workload in tam['workloads']:
        template = deployments[workload['name']]['spec']['template']
        docs.append({'kind': 'Pod', 'metadata': {'name': workload['name'], 'namespace': ns,
                     'labels': template['metadata']['labels']}, 'spec': template['spec']})
        workload['kind'] = 'Pod'
    observed = evaluate(docs + policies + data['control-policies']['items'], tam)
    return {r['id']: ('match' if observed[r['id']] == r['expected'] else
                     'under-permission' if r['expected'] == 'allow' else 'over-permission')
            for r in tam['relations']}


def prepare(source, output):
    data = validate_bundle(source)
    baseline = data['baseline']['items']
    if any(v != 'match' for v in reference_labels(data, baseline).values()):
        raise ValueError('Static baseline does not match TAM')
    cases = deepcopy(data['cases'])
    seed = next(c for c in cases if c['id'] == 'peer-mismatch')
    target = next(p for p in baseline if resource_key(p) == seed['mutation']['resource'])
    ingress = target['spec']['ingress']
    if len(ingress) != 1 or len(ingress[0]['ports']) != 1:
        raise ValueError('Expected one grant with one numeric TCP port')
    port = ingress[0]['ports'][0]
    if port['protocol'] != 'TCP' or type(port['port']) is not int:
        raise ValueError('Expected numeric TCP port')
    changed_port = 65535 if port['port'] != 65535 else 65534
    specs = [
        ('port-mismatch', 'M14', ['spec', 'ingress', 0, 'ports'], [dict(port, port=changed_port)]),
        ('protocol-mismatch', 'M18', ['spec', 'ingress', 0, 'ports'], [dict(port, protocol='UDP')]),
        ('missing-rule', 'EXT02', ['spec', 'ingress'], []),
        ('extra-open-rule', 'EXT03', ['spec', 'ingress'], ingress + [{}]),
        ('target-mismatch', 'M01', ['spec', 'podSelector'], {'matchLabels': {'npg-application': 'nonexistent'}}),
        ('missing-app-policy', 'M22', [], None),
    ]
    extra_seed = next(c for c in cases if c['id'] == 'extra-peer')
    for name, operator, path, replacement in specs:
        old = target
        for key in path:
            old = old[key]
        patch = {'resource': resource_key(target), 'path': path, 'before': deepcopy(old),
                 'action': 'replace' if path else 'delete-resource'}
        if path:
            patch['after'] = deepcopy(replacement)
        case = deepcopy(extra_seed if name == 'extra-open-rule' else seed)
        case.update(id=name, operator=operator, mutation=patch,
                    afterSha256=digest(apply_mutation(baseline, patch)),
                    review={'decision': 'pending', 'evaluationEligible': False, 'reviewers': []},
                    rationale=('Candidate derived from the existing target relations; witness policy remains. '
                               'TCP relations only, including the protocol mutation. Independent review required.'))
        cases.append(case)
    for case in cases:
        labels = reference_labels(data, apply_mutation(baseline, case['mutation']))
        if labels != case['expected']['labels']:
            raise ValueError('Candidate labels disagree with static model: ' + case['id'])
    output.mkdir(parents=True, exist_ok=False)
    for name in json.loads((source / 'bundle-hashes.json').read_text()):
        (output / name).write_bytes((source / name).read_bytes())
    write(output / 'cases.json', cases)
    write(output / 'candidate-provenance.json', {
        'version': 'extended-candidates-v2', 'historicalReconstruction': False,
        'sourceManifestSha256': hashlib.sha256((source / 'bundle-hashes.json').read_bytes()).hexdigest(),
        'labelBasis': 'Existing target-specific allow/deny candidate labels; checked against static model.',
        'designReference': 'docs/sprint-6/chuan-bi-mutation-mo-rong-20261118.md',
        'runtimeExecuted': False, 'mainEvaluationEligible': False,
        'independentReview': 'pending', 'caseCount': len(cases)})
    write(output / 'bundle-hashes.json', {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
          for p in sorted(output.glob('*.json')) if p.name != 'bundle-hashes.json'})
    validate_bundle(output)
    return len(cases)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps({'cases': prepare(args.source, args.output), 'runtimeExecuted': False}))
