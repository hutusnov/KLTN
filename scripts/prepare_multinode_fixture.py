"""Freeze same-node/cross-node remediation fixtures without contacting a cluster."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import yaml

from netpolguard.mutations.model import evaluate
from netpolguard.tam import validate_tam

ROOT = Path(__file__).resolve().parents[1]


STAGES = ('baseline', 'blocked', 'restored-blocked', 'open', 'restored-open')
EXPECTED = {'baseline': {}, 'blocked': {'frontend-to-api': 'under-permission'},
            'open': {'outsider-to-api': 'over-permission'}}


def documents(folder, name):
    return list(yaml.safe_load_all((folder / name).read_text(encoding='utf8')))


def spread_rules(nodes):
    host = 'kubernetes.io/hostname'
    return {
        'nodeAffinity': {'requiredDuringSchedulingIgnoredDuringExecution': {
            'nodeSelectorTerms': [{'matchExpressions': [{'key': host, 'operator': 'In', 'values': nodes}]}]}},
        'podAntiAffinity': {'requiredDuringSchedulingIgnoredDuringExecution': [
            {'labelSelector': {'matchLabels': {'app': 'api'}}, 'topologyKey': host}]}
    }


def validate_fixture(folder, assignments, namespace):
    tam, = documents(folder, 'tam.yaml')
    controls, = documents(folder, 'controls.json')
    if validate_tam(tam) or controls['sentinel']['namespace'] != namespace:
        raise ValueError('Invalid TAM or control scope')
    docs = documents(folder, 'app.yaml') + documents(folder, 'controls-app.yaml')
    model = []
    names = set()
    for obj in docs:
        if obj['kind'] == 'Service':  # The experiment targets Pod IPs.
            continue
        if obj['kind'] != 'Deployment':
            model.append(obj)
            continue
        name = obj['metadata']['name']
        template = obj['spec']['template']
        spread = name == 'api' and isinstance(assignments[name], list)
        placement = ({'affinity': spread_rules(assignments[name])} if spread else
                     {'nodeSelector': {'kubernetes.io/hostname': assignments[name]}})
        if (name in names or obj['metadata']['namespace'] != namespace
                or obj['spec']['replicas'] != (2 if spread else 1)
                or {k: v for k, v in template['spec'].items() if k in ('affinity', 'nodeSelector')} != placement):
            raise ValueError('Unexpected placement')
        names.add(name)
        model.append({'kind': 'Pod', 'metadata': {'namespace': namespace, 'name': name,
                                                  'labels': template['metadata']['labels']}})
    if names != assignments.keys() or len(tam['relations']) != 3:
        raise ValueError('Incomplete topology')
    for state, expected in EXPECTED.items():
        actual = evaluate(model + documents(folder, state + '.yaml'), tam)
        drift = {r['id']: 'under-permission' if r['expected'] == 'allow' else 'over-permission'
                 for r in tam['relations'] if actual[r['id']] != r['expected']}
        if drift != expected:
            raise ValueError('Changed policy semantics: ' + state)
    return tam, controls


def prepare(output, worker_a, worker_b, spread_api=False):
    for node in (worker_a, worker_b):
        if len(node) > 63 or not all(re.fullmatch(r'[a-z0-9]([a-z0-9-]*[a-z0-9])?', part) for part in node.split('.')):
            raise ValueError('Explicit DNS-compatible worker names required')
    if worker_a == worker_b:
        raise ValueError('Two distinct workers required')
    out = Path(output)
    out.mkdir(parents=True, exist_ok=False)
    manifests = {}
    for placement in (('spread-api',) if spread_api else ('same-node', 'cross-node')):
        ns = 'npg-remediation-' + placement
        folder = out / placement
        folder.mkdir()
        target = worker_a if placement == 'same-node' else worker_b
        assignments = {'frontend': worker_a, 'outsider': worker_a,
                       'control': worker_a, 'api': target, 'npg-sentinel': target}

        if spread_api:
            assignments['api'] = [worker_a, worker_b]

        def remap(value):
            if isinstance(value, dict):
                return {k: remap(v) for k, v in value.items()}
            if isinstance(value, list):
                return [remap(v) for v in value]
            return ns if value == 'kltn-s2' else value

        for name in ('app.yaml', 'controls-app.yaml', 'baseline.yaml', 'blocked.yaml',
                     'open.yaml', 'tam.yaml', 'controls.json'):
            docs = [remap(d) for d in yaml.safe_load_all(
                (ROOT / 'examples/runtime' / name).read_text(encoding='utf-8')) if d]
            for doc in docs:
                if doc.get('kind') == 'Namespace':
                    doc['metadata'].setdefault('labels', {})['netpolguard.io/purpose'] = 'remediation-sandbox'
                if doc.get('kind') == 'Deployment':
                    doc['spec']['replicas'] = 1
                    doc['spec']['template']['spec']['nodeSelector'] = {
                        'kubernetes.io/hostname': assignments[doc['metadata']['name']]}
                    if spread_api and doc['metadata']['name'] == 'api':
                        doc['spec']['replicas'] = 2
                        spec = doc['spec']['template']['spec']
                        del spec['nodeSelector']
                        spec['affinity'] = spread_rules(assignments['api'])
            content = json.dumps(docs[0], indent=2) if name.endswith('.json') else yaml.safe_dump_all(docs, sort_keys=False)
            (folder / name).write_text(content, encoding='utf-8')
        validate_fixture(folder, assignments, ns)
        manifests[placement] = {'stages': list(STAGES), 'modeledDrift': EXPECTED,
                                'namespace': ns, 'expectedNodes': assignments,
            'deploymentCount': 5, 'replicasPerDeployment': 1, 'tamRelations': 3,
            'applicationPorts': ['TCP/8080'],
            'controlPorts': ['TCP/8090', 'TCP/8091'],
            'cases': ['baseline', 'blocked', 'open'],
            'runtimeExecuted': False,
            'sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(folder.iterdir())}}
        if spread_api:
            manifests[placement]['replicasPerDeployment'] = {k: 2 if k == 'api' else 1 for k in assignments}
    (out / 'manifest.json').write_text(json.dumps(manifests, indent=2), encoding='utf-8')
    return manifests


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    parser.add_argument('--worker-a', required=True)
    parser.add_argument('--worker-b', required=True)
    parser.add_argument('--spread-api', action='store_true')
    args = parser.parse_args()
    prepare(args.output, args.worker_a, args.worker_b, args.spread_api)
