"""Small reference interpreter for the explicitly supported micro-fixture subset.

This is a specification cross-check, not an independent empirical ground truth.
Unsupported fields fail closed as an exception (never interpreted as deny).
"""


class UnsupportedPolicy(ValueError):
    pass


def selector_matches(selector, labels):
    if set(selector) - {'matchLabels'}:
        raise UnsupportedPolicy('Only matchLabels selectors are supported')
    return all(labels.get(k) == v for k, v in selector.get('matchLabels', {}).items())


def policy_types(spec):
    return spec.get('policyTypes', ['Ingress'] + (['Egress'] if spec.get('egress') else []))


def validate_subset(documents):
    for obj in documents:
        if obj['kind'] != 'NetworkPolicy':
            if obj['kind'] not in ('Namespace', 'Pod'):
                raise UnsupportedPolicy('Unsupported resource kind')
            continue
        spec = obj['spec']
        if set(spec) - {'podSelector', 'policyTypes', 'ingress', 'egress'}:
            raise UnsupportedPolicy('Unsupported policy field')
        selector_matches(spec['podSelector'], {})
        types = policy_types(spec)
        if not types or set(types) - {'Ingress', 'Egress'}:
            raise UnsupportedPolicy('Invalid policyTypes')
        for direction, peer_key in (('ingress', 'from'), ('egress', 'to')):
            if spec.get(direction) and direction.title() not in types:
                raise UnsupportedPolicy('Rules conflict with policyTypes')
            for rule in spec.get(direction, []):
                if set(rule) - {peer_key, 'ports'}:
                    raise UnsupportedPolicy('Unsupported rule field')
                for peer in rule.get(peer_key, []):
                    if set(peer) - {'podSelector', 'namespaceSelector'}:
                        raise UnsupportedPolicy('ipBlock and other peer fields are unsupported')
                    for value in peer.values():
                        selector_matches(value, {})
                for port in rule.get('ports', []):
                    if set(port) - {'protocol', 'port'}:
                        raise UnsupportedPolicy('Port ranges are unsupported')
                    if port.get('protocol', 'TCP') not in ('TCP', 'UDP'):
                        raise UnsupportedPolicy('Unsupported protocol')
                    if 'port' in port and (type(port['port']) is not int or not 1 <= port['port'] <= 65535):
                        raise UnsupportedPolicy('Only numeric ports 1..65535 are supported')


def evaluate(documents, tam):
    validate_subset(documents)
    namespaces = {o['metadata']['name']: o['metadata'].get('labels', {})
                  for o in documents if o['kind'] == 'Namespace'}
    pods = {(o['metadata']['namespace'], o['metadata']['name']): o
            for o in documents if o['kind'] == 'Pod'}
    workloads = {w['id']: pods[(w['namespace'], w['name'])] for w in tam['workloads']}
    for w in tam['workloads']:
        if not selector_matches({'matchLabels': w['matchLabels']}, workloads[w['id']]['metadata']['labels']):
            raise UnsupportedPolicy('Stable workload identity no longer matches TAM')
    policies = [o for o in documents if o['kind'] == 'NetworkPolicy']

    def permits(local, remote, relation, direction):
        ns = local['metadata']['namespace']
        selected = [p for p in policies if p['metadata']['namespace'] == ns
                    and direction in policy_types(p['spec'])
                    and selector_matches(p['spec']['podSelector'], local['metadata']['labels'])]
        if not selected:
            return True
        remote_ns = remote['metadata']['namespace']

        def peer_matches(peer):
            if not peer:
                return True
            if 'namespaceSelector' in peer:
                if not selector_matches(peer['namespaceSelector'], namespaces[remote_ns]):
                    return False
            elif remote_ns != ns:
                return False
            return selector_matches(peer.get('podSelector', {}), remote['metadata']['labels'])

        key = 'from' if direction == 'Ingress' else 'to'
        for policy in selected:
            for rule in policy['spec'].get(direction.lower(), []):
                peers, ports = rule.get(key, []), rule.get('ports', [])
                peer_ok = not peers or any(peer_matches(peer) for peer in peers)
                port_ok = not ports or any(p.get('protocol', 'TCP') == relation['protocol']
                                          and ('port' not in p or p['port'] == relation['port']) for p in ports)
                if peer_ok and port_ok:
                    return True
        return False

    return {r['id']: ('allow' if permits(workloads[r['destination']], workloads[r['source']], r, 'Ingress')
                     and permits(workloads[r['source']], workloads[r['destination']], r, 'Egress') else 'deny')
            for r in tam['relations']}
