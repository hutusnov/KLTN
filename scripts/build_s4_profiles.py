"""Compile frozen app sources + explicit connectivity candidates into TAM v1alpha1."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import yaml

from netpolguard.mutations.corpus import apply_mutation, digest, resource_key
from netpolguard.oam import tam_digest
from netpolguard.tam import validate_tam
from netpolguard.runtime.dedicated import IMAGE

ROOT = Path(__file__).resolve().parents[1]


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def helper(name, namespace, listener=False):
    script = 'import time;time.sleep(86400)'
    if listener:
        script = "import socket,threading,time\ndef serve(p):\n s=socket.socket();s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1);s.bind(('0.0.0.0',p));s.listen(128)\n while True:\n  c,_=s.accept();c.close()\nfor p in (8090,8091):threading.Thread(target=serve,args=(p,),daemon=True).start()\ntime.sleep(86400)"
    container = {'name': name, 'image': IMAGE, 'command': ['python3', '-c', script],
                 'resources': {'requests': {'cpu': '5m', 'memory': '16Mi'}, 'limits': {'cpu': '100m', 'memory': '64Mi'}}}
    if listener:
        container['readinessProbe'] = {'tcpSocket': {'port': 8090}, 'periodSeconds': 2}
    return {'apiVersion': 'apps/v1', 'kind': 'Deployment', 'metadata': {'name': name, 'namespace': namespace},
            'spec': {'replicas': 1, 'selector': {'matchLabels': {'npg-helper': name}}, 'template': {
                'metadata': {'labels': {'npg-helper': name}}, 'spec': {'automountServiceAccountToken': False, 'containers': [container]}}}}


def policy(name, ns, selector, rules):
    return {'apiVersion': 'networking.k8s.io/v1', 'kind': 'NetworkPolicy', 'metadata': {'name': name, 'namespace': ns},
            'spec': {'podSelector': {'matchLabels': selector}, 'policyTypes': ['Ingress'], 'ingress': rules}}


def build(folder, output=None):
    key = folder.name
    ns = 'kltn-s4-' + key
    lock = json.loads((folder / 'source-lock.json').read_text())
    images = json.loads((folder / 'image-lock.json').read_text())['images']
    raw = [d for path in lock['manifests'] for d in yaml.safe_load_all((folder / 'upstream' / path).read_text(encoding='utf-8')) if d]
    deployments = {d['metadata']['name']: d for d in raw if d['kind'] == 'Deployment'}
    services = {d['metadata']['name']: d for d in raw if d['kind'] == 'Service'}
    app = deepcopy(raw)
    changes = []
    for d in app:
        d['metadata']['namespace'] = ns
        if d['kind'] == 'Service':
            if d['spec'].get('type', 'ClusterIP') != 'ClusterIP':
                changes.append(d['metadata']['name'] + ': external Service changed to ClusterIP; no public exposure needed')
            d['spec']['type'] = 'ClusterIP'
            for p in d['spec']['ports']:
                p.pop('nodePort', None)
        if d['kind'] != 'Deployment':
            continue
        spec = d['spec']['template']['spec']
        d['spec']['replicas'] = 1
        d['spec']['template']['metadata']['labels']['npg-application'] = key
        if spec.pop('initContainers', None):
            changes.append(d['metadata']['name'] + ': removed frontend-check init container; runner waits for all Deployments, source-probe backend rejects init containers')
        for c in spec['containers']:
            c['image'] = images[c['image']]
            c['imagePullPolicy'] = 'IfNotPresent'
            ports = c.get('ports', [])
            if ports and not c.get('readinessProbe'):
                c['readinessProbe'] = {'tcpSocket': {'port': ports[0]['containerPort']}, 'periodSeconds': 5, 'timeoutSeconds': 2, 'failureThreshold': 12}
                changes.append(d['metadata']['name'] + ': TCP readiness added (not a business transaction test)')
            if key == 'teastore':
                c['resources'] = {'requests': {'cpu': '50m', 'memory': '128Mi'}, 'limits': {'cpu': '1000m', 'memory': '512Mi'}}
                if d['metadata']['name'] != 'teastore-db':
                    c['resources']['requests']['memory'] = '256Mi'
                    c['resources']['limits']['memory'] = '768Mi'
                    c.setdefault('env', []).append({'name': 'CATALINA_OPTS', 'value': '-Xms64m -Xmx256m'})
                    changes.append(d['metadata']['name'] + ': CATALINA_OPTS fixes heap at 64/256Mi; memory request/limit 256/768Mi. Upstream start.sh overwrites JAVA_OPTS; its memory configurator reads a cgroup-v1-only path.')
    newdeps = {d['metadata']['name']: d for d in app if d['kind'] == 'Deployment'}
    edges = {}
    unresolved = []

    def add(src, svc, port, evidence):
        placeholder = re.fullmatch(r'\$\{([^}:]+):([^}]+)\}', svc)
        if placeholder and src in deployments:
            containers = deployments[src]['spec']['template']['spec']['containers']
            environment = {v['name']: v.get('value') for c in containers for v in c.get('env', [])}
            variable, default = placeholder.groups()
            if not any(c.get('envFrom') for c in containers) and variable not in environment and variable.upper() not in environment:
                evidence = {**evidence, 'placeholder': svc, 'resolvedDefault': default, 'basis': 'Pinned manifest has no env/envFrom override for this property'}
                svc = default
        if src not in deployments or svc not in services:
            unresolved.append({'source': src, 'service': svc, 'servicePort': port, 'evidence': evidence})
            return
        service = services[svc]
        selected = [name for name, dep in deployments.items() if service['spec'].get('selector') and all(
            dep['spec']['template']['metadata']['labels'].get(k) == v for k, v in service['spec']['selector'].items())]
        ports = [p for p in service['spec']['ports'] if p['port'] == int(port)]
        if len(selected) != 1 or len(ports) != 1:
            raise ValueError('Ambiguous Service: ' + svc)
        dest = selected[0]
        target = ports[0].get('targetPort', ports[0]['port'])
        if isinstance(target, str):
            target = next(p['containerPort'] for c in deployments[dest]['spec']['template']['spec']['containers'] for p in c.get('ports', []) if p.get('name') == target)
        item = edges.setdefault((src, dest, target), {'source': src, 'destination': dest, 'port': target, 'protocol': 'TCP', 'expected': 'allow', 'service': svc, 'servicePort': port, 'evidence': []})
        if evidence not in item['evidence']:
            item['evidence'].append(evidence)

    if key == 'online-boutique':
        for name, dep in deployments.items():
            for c in dep['spec']['template']['spec']['containers']:
                for env in c.get('env', []):
                    match = re.fullmatch(r'([a-z][a-z0-9-]+):(\d+)', env.get('value', ''))
                    if match:
                        add(name, match[1], int(match[2]), {'file': lock['manifests'][0], 'env': env['name']})
    elif key == 'teastore':
        for name, dep in deployments.items():
            env = {v['name']: v.get('value') for c in dep['spec']['template']['spec']['containers'] for v in c.get('env', [])}
            if env.get('REGISTRY_HOST'):
                add(name, env['REGISTRY_HOST'], 8080, {'file': lock['manifests'][0], 'env': 'REGISTRY_HOST'})
            if env.get('DB_HOST'):
                add(name, env['DB_HOST'], int(env['DB_PORT']), {'file': lock['manifests'][0], 'env': 'DB_HOST/DB_PORT'})
        # Explicit module-level references are candidate dependencies, not dynamic trace completeness.
        for path in sorted((folder / 'upstream/services').rglob('*.java')):
            module = path.relative_to(folder / 'upstream/services').parts[0].split('.')[-1]
            src = 'teastore-' + module
            for lineno, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
                if not re.search(r'loadBalance|CRUDOperations|preInitialize|multicastREST', line):
                    continue
                for dest in re.findall(r'Service\.(AUTH|PERSISTENCE|IMAGE|RECOMMENDER)', line):
                    add(src, 'teastore-' + dest.lower(), 8080, {'file': path.relative_to(folder / 'upstream').as_posix(), 'line': lineno})
    else:
        for path in sorted((folder / 'upstream').rglob('*')):
            if not path.is_file() or path.suffix not in ('.java', '.yml', '.yaml', '.conf'):
                continue
            rel = path.relative_to(folder / 'upstream').as_posix()
            src = rel.split('/')[0]
            if src not in deployments:
                continue
            content = path.read_text(encoding='utf-8')
            for lineno, line in enumerate(content.splitlines(), 1):
                for svc, port in re.findall(r'(?:http://|https://)(ts-[a-z0-9-]+):(\d+)', line):
                    add(src, svc, int(port), {'file': rel, 'line': lineno})
            if path.name == 'application.yml':
                config = yaml.safe_load(content)
                mongo = config.get('spring', {}).get('data', {}).get('mongodb', {})
                if mongo.get('host'):
                    add(src, mongo['host'], int(mongo.get('port', 27017)), {'file': rel, 'key': 'spring.data.mongodb'})
    connections = sorted(edges.values(), key=lambda e: (e['source'], e['destination'], e['port']))
    # Every Service endpoint also receives an explicitly authored negative control.
    endpoints = set()
    for svc in services.values():
        for p in svc['spec']['ports']:
            selected = [n for n, d in deployments.items() if svc['spec'].get('selector') and all(d['spec']['template']['metadata']['labels'].get(k) == v for k, v in svc['spec']['selector'].items())]
            if len(selected) == 1:
                target = p.get('targetPort', p['port'])
                if isinstance(target, str):
                    target = next(q['containerPort'] for c in deployments[selected[0]]['spec']['template']['spec']['containers'] for q in c.get('ports', []) if q.get('name') == target)
                endpoints.add((selected[0], target))
    relations = [{k: c[k] for k in ('source', 'destination', 'port', 'protocol', 'expected')} for c in connections]
    relations += [{'source': 'npg-outsider', 'destination': n, 'port': p, 'protocol': 'TCP', 'expected': 'deny'} for n, p in sorted(endpoints)]
    for i, r in enumerate(relations, 1):
        r['id'] = 'r%03d' % i
    helpers = [helper(n, ns, n == 'npg-sentinel') for n in ('npg-witness', 'npg-outsider', 'npg-sentinel')]
    workloads = [{'id': name, 'kind': 'Deployment', 'name': name, 'namespace': ns, 'matchLabels': dep['spec']['selector']['matchLabels']} for name, dep in sorted(newdeps.items())]
    workloads += [{'id': d['metadata']['name'], 'kind': 'Deployment', 'name': d['metadata']['name'], 'namespace': ns, 'matchLabels': d['spec']['selector']['matchLabels']} for d in helpers[:2]]
    tam = {'apiVersion': 'netpolguard/v1alpha1', 'kind': 'TargetAccessMatrix', 'metadata': {'name': key, 'revision': 's4-candidate-1'}, 'workloads': workloads, 'relations': relations}
    if validate_tam(tam):
        raise ValueError(str(validate_tam(tam)))
    policies = []
    for name in sorted({n for n, p in endpoints}):
        policies.append(policy('app-' + name, ns, newdeps[name]['spec']['selector']['matchLabels'], [
            {'from': [{'podSelector': {'matchLabels': {'npg-application': key}}}],
             'ports': [{'port': p, 'protocol': 'TCP'} for n, p in sorted(endpoints) if n == name]}]))
    control_policies = [policy('npg-witness-access', ns, {'npg-application': key}, [{'from': [{'podSelector': {'matchLabels': {'npg-helper': 'npg-witness'}}}]}]),
                        policy('npg-sentinel-ingress', ns, {'npg-helper': 'npg-sentinel'}, [{'ports': [{'port': 8090, 'protocol': 'TCP'}]}])]
    generated = output or folder / 'generated'
    generated.mkdir(parents=True, exist_ok=False)
    dump(generated / 'app.json', {'apiVersion': 'v1', 'kind': 'List', 'items': app + helpers})
    dump(generated / 'baseline.json', {'apiVersion': 'v1', 'kind': 'List', 'items': policies})
    dump(generated / 'control-policies.json', {'apiVersion': 'v1', 'kind': 'List', 'items': control_policies})
    dump(generated / 'tam.json', tam)
    dump(generated / 'controls.json', {'listenerSource': 'npg-witness', 'sentinel': {'id': 'sentinel', 'namespace': ns, 'podSelector': {'npg-helper': 'npg-sentinel'}}, 'ports': {'TCP': {'allow': 8090, 'deny': 8091}}})
    dump(generated / 'connectivity.json', {'basis': 'Static source/configuration candidates plus explicit outsider-deny intent; not inferred from NetworkPolicy.', 'review': 'pending', 'connections': connections, 'unresolved': unresolved, 'negativeIntent': 'npg-outsider must not reach any declared application Service listener. Undeclared relations remain unknown.'})
    dump(generated / 'inventory.json', {'deployments': [{'name': n, 'selector': d['spec']['selector'], 'containers': d['spec']['template']['spec']['containers'], 'replicas': 1} for n, d in sorted(newdeps.items())], 'services': [d for d in app if d['kind'] == 'Service'], 'podInventory': 'Collected live per run; controller template is not an observed Pod.'})
    target = next(p for p in policies if any(r['destination'] == p['metadata']['name'][4:] and r['expected'] == 'allow' for r in relations))
    before = target['spec']['ingress'][0]['from']
    cases = []
    for name, operator, after in [('peer-mismatch', 'M08', [{'podSelector': {'matchLabels': {'npg-application': 'nonexistent'}}}]),
                                  ('extra-peer', 'M05', before + [{'podSelector': {'matchLabels': {'npg-helper': 'npg-outsider'}}}]),
                                  ('equivalent-peer', 'C04-style', before + deepcopy(before))]:
        patch = {'resource': resource_key(target), 'path': ['spec', 'ingress', 0, 'from'], 'action': 'replace', 'before': before, 'after': after}
        mutant = apply_mutation(policies, patch)
        labels = {r['id']: ('under-permission' if name == 'peer-mismatch' and r['expected'] == 'allow' else 'over-permission' if name == 'extra-peer' and r['expected'] == 'deny' else 'match') if r['destination'] == target['metadata']['name'][4:] else 'match' for r in relations}
        case = {'id': name, 'operator': operator, 'mutation': patch, 'baselineSha256': digest(policies), 'afterSha256': digest(mutant), 'tamSha256': tam_digest(tam),
                'expected': {'apiValid': True, 'labels': labels, 'affectedRelationIds': [rid for rid, v in labels.items() if v != 'match']},
                'review': {'decision': 'pending', 'evaluationEligible': False, 'reviewers': []}, 'rationale': 'Application ingress peer change; separate witness policy retained. Labels authored before runtime; diagnostic until independent review.'}
        cases.append(case)
    dump(generated / 'cases.json', cases)
    config = {'name': key, 'namespace': ns, 'schemaVersion': 1, 'sourceCommit': lock['commit'], 'scope': 'full upstream application, one replica; explicit static TCP intent subset; ingress-only broad internal baseline',
              'baselinePolicyDesign': 'All application identities may reach declared application Service ports. Witness separately allowed. Outsider explicitly denied. Not a least-privilege business-policy claim.',
              'adaptations': changes, 'minimumHeadroomMi': 1024, 'baselineAccepted': False, 'review': 'pending'}
    dump(generated / 'profile.json', config)
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(generated.iterdir())}
    dump(generated / 'bundle-hashes.json', hashes)
    print(key, len(newdeps), 'deployments,', len(connections), 'allow,', len(endpoints), 'deny', flush=True)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', help='New root for regenerated profiles; frozen sources remain unchanged')
    args = parser.parse_args()
    output = Path(args.output) if args.output else None
    if output:
        output.mkdir(parents=True, exist_ok=False)
    for directory in sorted((ROOT / 'benchmarks/applications').iterdir()):
        if directory.is_dir():
            build(directory, output / directory.name if output else None)
