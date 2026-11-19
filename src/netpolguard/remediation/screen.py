"""Conservative preservation check for the supported ingress-only policy subset.

This checks declared labels and one policy's grants, not effective cluster reachability.
Overlapping policies could make a removed grant redundant; runtime verification remains required.
"""
from .core import policy


def lost_declared_grants(tam, before, after):
    before, after = policy(before), policy(after)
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
    return sorted(r['id'] for r in tam['relations'] if r['expected'] == 'allow'
                  and grants(before, r) and not grants(after, r))
