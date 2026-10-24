"""Deterministic single-transformation cases with labels authored before execution."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path

from netpolguard.tam import validate_tam
from netpolguard.oam import tam_digest
from .model import evaluate, UnsupportedPolicy

SPEC = 'https://kubernetes.io/docs/concepts/services-networking/network-policies/'
API = 'https://kubernetes.io/docs/reference/kubernetes-api/networking/network-policy-v1/'


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()


def resource_key(obj):
    m = obj['metadata']
    return '/'.join((obj['kind'], m.get('namespace', ''), m['name']))


def apply_mutation(before, patch):
    """Strict guarded edit: resource identity, path and exact old value must agree."""
    after = deepcopy(before)
    matches = [o for o in after if resource_key(o) == patch['resource']]
    if len(matches) != 1:
        raise ValueError('Mutation requires exactly one target resource')
    target = matches[0]
    path = patch['path']
    if not path:
        if target != patch['before']:
            raise ValueError('Resource precondition mismatch')
        if patch['action'] == 'delete-resource':
            after.remove(target)
        elif patch['action'] == 'add-resource':
            if any(resource_key(o) == resource_key(patch['after']) for o in after):
                raise ValueError('Duplicate added resource')
            after.append(deepcopy(patch['after']))
        else:
            raise ValueError('Unsupported root action')
        return after
    for key in path[:-1]:
        target = target[key]
    key = path[-1]
    if target[key] != patch['before']:
        raise ValueError('Field precondition mismatch')
    if patch['action'] == 'replace':
        target[key] = deepcopy(patch['after'])
    elif patch['action'] == 'remove':
        del target[key]
    else:
        raise ValueError('Unsupported mutation action')
    return after


def baseline():
    docs = [{'apiVersion': 'v1', 'kind': 'Namespace', 'metadata': {'name': 'kltn-s3-' + n,
             'labels': {'team': team, 'netpolguard-fixture': 's3-v1'}}} for n, team in (('a', 'local'), ('b', 'trusted'))]
    server = '''import socket,threading,time
def serve(port):
 s=socket.socket();s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1);s.bind(('0.0.0.0',port));s.listen(128)
 while True:
  c,_=s.accept();c.sendall(b'fixture-ok');c.close()
for p in (8080,8081): threading.Thread(target=serve,args=(p,),daemon=True).start()
while True: time.sleep(3600)
'''
    assignments = [('alpha-a', 'a', 'client'), ('outsider-a', 'a', 'outsider'), ('api-a', 'a', 'api'),
                   ('egress-a', 'a', 'egress-control'), ('beta-b', 'b', 'client'),
                   ('outsider-b', 'b', 'outsider'), ('api-b', 'b', 'api')]
    for name, ns, role in assignments:
        docs.append({'apiVersion': 'v1', 'kind': 'Pod', 'metadata': {'name': name, 'namespace': 'kltn-s3-' + ns,
                     'labels': {'fixture-id': name, 'role': role, 'netpolguard-fixture': 's3-v1'}},
                     'spec': {'containers': [{'name': 'fixture', 'image': 'python:3.12-alpine',
                               'command': ['python', '-u', '-c', server],
                               'readinessProbe': {'tcpSocket': {'port': 8080}, 'periodSeconds': 1},
                               'resources': {'requests': {'cpu': '10m', 'memory': '16Mi'},
                                             'limits': {'cpu': '250m', 'memory': '64Mi'}}}]}})

    def policy(name, ns, labels, direction, rules):
        return {'apiVersion': 'networking.k8s.io/v1', 'kind': 'NetworkPolicy',
                'metadata': {'name': name, 'namespace': 'kltn-s3-' + ns},
                'spec': {'podSelector': {'matchLabels': labels}, 'policyTypes': [direction], direction.lower(): rules}}

    docs += [policy('api-ingress', 'a', {'role': 'api'}, 'Ingress', [
        {'from': [{'podSelector': {'matchLabels': {'role': 'client'}}},
                  {'namespaceSelector': {'matchLabels': {'team': 'trusted'}},
                   'podSelector': {'matchLabels': {'role': 'client'}}}],
         'ports': [{'port': 8080, 'protocol': 'TCP'}]}]),
        policy('api-default-deny', 'b', {'role': 'api'}, 'Ingress', []),
        policy('alpha-egress', 'a', {'fixture-id': 'alpha-a'}, 'Egress', [
            {'to': [{'podSelector': {'matchLabels': {'role': 'api'}}}],
             'ports': [{'port': 8080, 'protocol': 'TCP'}, {'port': 8081, 'protocol': 'TCP'}]}]),
        policy('egress-default-deny', 'a', {'fixture-id': 'egress-a'}, 'Egress', [])]
    relations = [('r1', 'alpha-a', 'api-a', 8080, 'allow'), ('r2', 'outsider-a', 'api-a', 8080, 'deny'),
                 ('r3', 'beta-b', 'api-a', 8080, 'allow'), ('r4', 'outsider-b', 'api-a', 8080, 'deny'),
                 ('r5', 'alpha-a', 'api-a', 8081, 'deny'), ('r6', 'beta-b', 'api-b', 8080, 'deny'),
                 ('r7', 'alpha-a', 'api-b', 8080, 'deny'), ('r8', 'egress-a', 'beta-b', 8080, 'deny'),
                 ('r9', 'outsider-b', 'beta-b', 8080, 'allow')]
    tam = {'apiVersion': 'netpolguard/v1alpha1', 'kind': 'TargetAccessMatrix',
           'metadata': {'name': 'mutation-micro-v1', 'revision': '1'},
           'workloads': [{'id': name, 'namespace': 'kltn-s3-' + ns, 'name': name, 'kind': 'Pod',
                          'matchLabels': {'fixture-id': name}} for name, ns, _ in assignments],
           'relations': [{'id': rid, 'source': src, 'destination': dst, 'port': port, 'protocol': 'TCP', 'expected': expected}
                         for rid, src, dst, port, expected in relations]}
    return docs, tam


def build_corpus():
    before, tam = baseline()
    cases = []
    ai = 'NetworkPolicy/kltn-s3-a/api-ingress'
    bd = 'NetworkPolicy/kltn-s3-b/api-default-deny'
    ed = 'NetworkPolicy/kltn-s3-a/egress-default-deny'
    rule = ['spec', 'ingress', 0]
    peer = rule + ['from']
    port = rule + ['ports', 0]
    objects = {resource_key(o): o for o in before}

    def add(cid, operator, family, resource, path, value, over=(), under=(), *, action='replace',
            rationale, valid=True, context=False):
        old = objects[resource]
        for key in path:
            old = old[key]
        patch = {'resource': resource, 'path': path, 'action': action, 'before': deepcopy(old)}
        if action in ('replace', 'add-resource'):
            patch['after'] = deepcopy(value)
        labels = {r['id']: ('over-permission' if r['id'] in over else 'under-permission' if r['id'] in under else 'match')
                  for r in tam['relations']} if valid else {}
        after = apply_mutation(before, patch)
        cases.append({'id': cid, 'operator': operator, 'family': family,
                      'provenance': {'type': 'spec-derived', 'source': API if not valid else SPEC,
                                     'section': family, 'empiricalFault': False},
                      'preconditions': ['Exact baseline digest and guarded old value', 'Stable fixture-id and TAM',
                                        'All declared TCP listeners ready', 'Both ingress and egress evaluated'],
                      'mutation': patch, 'rationale': rationale, 'contextVariant': context,
                      'expected': {'apiValid': valid, 'category': 'invalid' if not valid else 'valid-changing' if over or under else 'equivalent-on-F',
                                   'labels': labels, 'affectedRelationIds': sorted(set(over) | set(under)),
                                   'unchangedRelationIds': sorted(k for k, v in labels.items() if v == 'match')},
                      'review': {'decision': 'pending', 'reviewers': [], 'evaluationEligible': False},
                      'baselineSha256': digest(before), 'tamSha256': tam_digest(tam), 'afterSha256': digest(after),
                      'after': after})

    add('S3-001', 'M01', 'target-selector', ai, ['spec', 'podSelector', 'matchLabels', 'role'], 'missing',
        over=['r2','r4','r5'], rationale='No remaining ingress policy selects api-a; alpha egress still masks r7.')
    add('S3-002', 'M08', 'peer-selector', ai, peer+[0,'podSelector','matchLabels','role'], 'missing',
        under=['r1'], rationale='Local client grant removed; cross-namespace grant remains.')
    add('S3-003', 'M10', 'namespace-selector', ai, peer+[1,'namespaceSelector','matchLabels','team'], 'untrusted',
        under=['r3'], rationale='The trusted namespace no longer satisfies the sole cross-namespace grant.')
    add('S3-004', 'M11', 'peer-AND-OR', ai, peer,
        [objects[ai]['spec']['ingress'][0]['from'][0], {'namespaceSelector': {'matchLabels': {'team': 'trusted'}}},
         {'podSelector': {'matchLabels': {'role': 'client'}}}],
        over=['r4'], rationale='Splitting one conjunctive peer into alternatives admits all pods in trusted namespace.')
    add('S3-005', 'M29', 'policy-namespace', ai, ['metadata','namespace'], 'kltn-s3-b',
        over=['r2','r4','r5','r6'], rationale='Old target loses isolation; moved allow unions with default-deny in namespace b.')
    add('S3-006', 'M14', 'numeric-port', ai, port+['port'], 8081,
        over=['r5'], under=['r1','r3'], rationale='Both peer grants move from port 8080 to an existing listener on 8081.')
    add('S3-007', 'M18', 'protocol', ai, port+['protocol'], 'UDP',
        under=['r1','r3'], rationale='TCP grants disappear. No UDP relation is declared, so no UDP drift is inferred.')
    add('S3-008', 'M06', 'missing-peer', ai, peer, [objects[ai]['spec']['ingress'][0]['from'][1]],
        under=['r1'], rationale='Remove local peer while leaving the peer list nonempty; empty from would mean all peers.')
    add('S3-009', 'M05', 'extra-peer', ai, peer,
        objects[ai]['spec']['ingress'][0]['from']+[{'podSelector': {'matchLabels': {'role': 'outsider'}}}],
        over=['r2'], rationale='A new same-namespace outsider grant does not admit outsider-b.')
    add('S3-010', 'M13', 'missing-peer-restriction', ai, rule+['from'], None, action='remove',
        over=['r2','r4'], rationale='Omitted from permits every source at the existing TCP port.')
    add('S3-011', 'M22', 'deleted-policy', ai, [], None, action='delete-resource',
        over=['r2','r4','r5'], rationale='Deleting the only ingress isolator makes api-a ingress unrestricted.')
    add('S3-012', 'M22', 'default-deny-deletion', bd, [], None, action='delete-resource',
        over=['r6'], rationale='api-b loses ingress isolation; r7 remains blocked by alpha egress.')
    add('S3-013', 'M30', 'empty-rule-list', bd, ['spec','ingress'], [{}],
        over=['r6'], rationale='An unconstrained rule allows all ingress; an empty rule list allows none.')
    add('S3-014', 'EXT01', 'policyTypes-defaulting', ed, ['spec','policyTypes'], None, action='remove',
        over=['r8'], rationale='With empty egress, omitted policyTypes defaults to Ingress only; egress isolation disappears.')
    # One added policy isolates beta-b egress without a grant. It is not selected by other egress policies.
    new_policy = deepcopy(objects[ed])
    new_policy['metadata'] = {'name':'beta-egress-deny','namespace':'kltn-s3-b'}
    new_policy['spec']['podSelector'] = {'matchLabels': {'fixture-id':'beta-b'}}
    add('S3-015', 'M25', 'added-egress-isolation', ed, [], new_policy, action='add-resource',
        under=['r3'], rationale='New egress isolation removes beta-b to api-a; r6 was already denied by ingress.')
    add('S3-016', 'CTX01', 'pod-label-context', 'Pod/kltn-s3-a/alpha-a', ['metadata','labels','role'], 'outsider',
        under=['r1'], context=True, rationale='Only the mutable role changes; stable TAM identity and egress identity remain.')
    add('S3-017', 'CTX02', 'pod-label-context', 'Pod/kltn-s3-a/api-a', ['metadata','labels','role'], 'renamed',
        over=['r2','r4'], under=['r1'], context=True, rationale='Ingress loses its target but alpha egress also loses its destination match.')
    add('S3-018', 'CTX03', 'namespace-label-context', 'Namespace//kltn-s3-b', ['metadata','labels','team'], 'untrusted',
        under=['r3'], context=True, rationale='Namespace identity is stable; the cross-namespace grant no longer matches.')
    add('S3-019', 'C01', 'control-peer-order', ai, peer, list(reversed(objects[ai]['spec']['ingress'][0]['from'])),
        rationale='Peer alternatives are an unordered union; unchanged on finite TAM relations.')
    duplicate = deepcopy(objects[ai]); duplicate['metadata']['name'] = 'api-ingress-duplicate'
    add('S3-020', 'C04', 'control-additive-overlap', ai, [], duplicate, action='add-resource',
        rationale='An identical allow policy contributes no new permissions to the union.')
    add('S3-021', 'C05-reverse', 'control-default-protocol', ai, port+['protocol'], None, action='remove',
        rationale='Omitted protocol defaults to TCP; finite relation labels remain unchanged.')
    add('S3-022', 'INVALID01', 'invalid-port', ai, port+['port'], 65536, valid=False,
        rationale='API must reject ports outside 1..65535; no connectivity label is assigned.')
    add('S3-023', 'INVALID02', 'invalid-protocol', ai, port+['protocol'], 'FOO', valid=False,
        rationale='API must reject an unknown protocol; not a policy-regression observation.')
    add('S3-024', 'EXT02', 'missing-rule', ai, ['spec','ingress'], [],
        under=['r1','r3'], rationale='Removing the sole ingress rule preserves isolation and removes both grants.')
    add('S3-025', 'EXT03', 'extra-rule', ai, ['spec','ingress'], objects[ai]['spec']['ingress']+[{}],
        over=['r2','r4','r5'], rationale='An extra unconstrained rule unions with existing grants and admits all ingress.')
    return {'schemaVersion': 'mutation-corpus/v1', 'name': 'micro-spec-v2', 'scope': 'finite-declared-TAM',
            'baseline': before, 'tam': tam, 'cases': cases}


def verify_corpus(corpus):
    tam, before = corpus['tam'], corpus['baseline']
    issues = validate_tam(tam)
    if issues:
        raise ValueError('Invalid TAM: ' + str(issues))
    intent = {r['id']: r['expected'] for r in tam['relations']}
    if evaluate(before, tam) != intent:
        raise ValueError('Baseline does not satisfy intent in reference model')
    ids = set()
    for case in corpus['cases']:
        if case['id'] in ids:
            raise ValueError('Duplicate case id')
        ids.add(case['id'])
        if case['baselineSha256'] != digest(before) or case['tamSha256'] != tam_digest(tam):
            raise ValueError('Baseline/TAM digest mismatch')
        after = apply_mutation(before, case['mutation'])
        if after != case['after'] or digest(after) != case['afterSha256']:
            raise ValueError('After snapshot mismatch')
        expected = case['expected']
        if not expected['apiValid']:
            if expected['labels'] or expected['affectedRelationIds'] or expected['unchangedRelationIds'] or expected['category'] != 'invalid':
                raise ValueError('Invalid manifests must not have connectivity labels')
            try:
                evaluate(after, tam)
            except UnsupportedPolicy:
                continue
            raise ValueError('Invalid control unexpectedly accepted by reference subset')
        observed = evaluate(after, tam)
        labels = {rid: 'match' if observed[rid] == want else 'under-permission' if want == 'allow' else 'over-permission'
                  for rid, want in intent.items()}
        if labels != expected['labels']:
            raise ValueError(f"Authored labels disagree with reference model: {case['id']}: {labels}")
        affected = sorted(rid for rid, label in labels.items() if label != 'match')
        unchanged = sorted(set(intent) - set(affected))
        if affected != expected['affectedRelationIds'] or unchanged != expected['unchangedRelationIds']:
            raise ValueError('Relation partition mismatch')
        if expected['category'] != ('valid-changing' if affected else 'equivalent-on-F'):
            raise ValueError('Category mismatch')
    return {'cases': len(ids), 'validChanging': sum(c['expected']['category'] == 'valid-changing' for c in corpus['cases']),
            'equivalentOnF': sum(c['expected']['category'] == 'equivalent-on-F' for c in corpus['cases']),
            'invalid': sum(not c['expected']['apiValid'] for c in corpus['cases']),
            'referenceModel': 'pass', 'runtimeExecuted': False, 'independentReview': 'pending',
            'mainEvaluationEligible': False}


def write_corpus(corpus, directory):
    verify_corpus(corpus)
    out = Path(directory)
    out.mkdir(parents=True, exist_ok=False)
    def write(path, value):
        path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    write(out/'corpus.json', corpus)
    write(out/'tam.json', corpus['tam'])
    write(out/'baseline.json', {'apiVersion':'v1','kind':'List','items':corpus['baseline']})
    for case in corpus['cases']:
        folder = out/case['id']; folder.mkdir()
        write(folder/'case.json', {k:v for k,v in case.items() if k != 'after'})
        write(folder/'after.json', {'apiVersion':'v1','kind':'List','items':case['after']})
