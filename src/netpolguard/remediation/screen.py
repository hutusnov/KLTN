"""Conservative preservation check for the supported ingress-only policy subset.

This checks declared labels and one policy's grants, not effective cluster reachability.
Overlapping policies could make a removed grant redundant; runtime verification remains required.
"""
from .core import digest, policy, require


def declared_grants(tam, document, expected):
    document = policy(document)
    workloads = {w['id']: w for w in tam['workloads']}
    def labels_match(selector, workload):
        return all(workload['matchLabels'].get(k) == v for k, v in selector['matchLabels'].items())
    def grants(document, relation):
        src, dst = workloads[relation['source']], workloads[relation['destination']]
        ns, spec = document['metadata']['namespace'], document['spec']
        if src['namespace'] != ns or dst['namespace'] != ns or not labels_match(spec['podSelector'], dst):
            return False
        return any(any(labels_match(peer['podSelector'], src) for peer in rule['from']) and
                   any(p['port'] == relation['port'] and p.get('protocol', 'TCP') == relation['protocol']
                       for p in rule['ports']) for rule in spec.get('ingress', []))
    return {r['id'] for r in tam['relations'] if r['expected'] == expected and grants(document, r)}


def lost_declared_grants(tam, before, after):
    return sorted(declared_grants(tam, before, 'allow') - declared_grants(tam, after, 'allow'))


def unwanted_declared_grants(tam, after):
    return sorted(declared_grants(tam, after, 'deny'))


def baseline_review(baseline, before, after):
    """Compare selector/transport tuples, without inferring effective access."""
    base, old, new = map(policy, (baseline, before, after))
    for doc in (old, new):
        require(doc['metadata'] == base['metadata'] and
                doc['spec']['podSelector'] == base['spec']['podSelector'],
                'Baseline policy identity or destination differs')

    def entries(doc):
        return {(tuple(sorted(peer['podSelector']['matchLabels'].items())),
                 port.get('protocol', 'TCP'), port['port'])
                for rule in doc['spec'].get('ingress', [])
                for peer in rule['from'] for port in rule['ports']}

    def render(items):
        return [dict(sourceMatchLabels=dict(labels), protocol=protocol, port=port)
                for labels, protocol, port in sorted(items)]

    expected, previous, current = map(entries, (base, old, new))
    return dict(baselineSha256=digest(base), effectiveAccessVerified=False,
                retainedOutsideBaseline=render((current & previous) - expected),
                addedOutsideBaseline=render(current - previous - expected),
                missingFromBaselineSet=render(expected - current))
