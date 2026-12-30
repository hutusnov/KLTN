"""Synthetic example for learning the UI. Never load research data here."""
from ..oam import tam_digest
from ..probe_planner import build_plan


def example():
    names = ['frontend', 'checkout', 'catalog', 'payments', 'redis', 'postgres']
    workloads = [dict(id=n, name=n, namespace='shop', kind='Deployment',
                      matchLabels={'app': n}) for n in names]
    edges = [('frontend', 'catalog', 8080, 'allow'), ('frontend', 'payments', 8081, 'deny'),
             ('checkout', 'payments', 8081, 'allow'), ('checkout', 'redis', 6379, 'allow'),
             ('catalog', 'redis', 6379, 'allow'), ('catalog', 'postgres', 5432, 'allow'),
             ('payments', 'postgres', 5432, 'deny'), ('frontend', 'postgres', 5432, 'deny')]
    relations = [dict(id='r%02d' % i, source=s, destination=t, port=p, protocol='TCP', expected=e)
                 for i, (s, t, p, e) in enumerate(edges, 1)]
    tam = dict(apiVersion='netpolguard/v1alpha1', kind='TargetAccessMatrix',
               metadata=dict(name='shop', revision='1'), workloads=workloads, relations=relations)

    def policy(peer):
        return dict(apiVersion='networking.k8s.io/v1', kind='NetworkPolicy',
                    metadata=dict(name='payments-ingress', namespace='shop'),
                    spec=dict(podSelector={'matchLabels': {'app': 'payments'}}, policyTypes=['Ingress'],
                              ingress=[{'from': [{'podSelector': {'matchLabels': {'app': peer}}}],
                                        'ports': [{'protocol': 'TCP', 'port': 8081}]}]))
    before, after = policy('checkout'), policy('frontend')

    def endpoint(name):
        return dict(namespace='shop', pod=name+'-demo', uid='demo-'+name, node='demo-node',
                    ip='10.0.0.'+str(names.index(name)+1), labels={'app': name})

    deps = [dict(apiVersion='apps/v1', kind='Deployment', metadata=dict(name=w['name'], namespace='shop'),
                 spec=dict(selector=dict(matchLabels=w['matchLabels']),
                           template=dict(metadata=dict(labels=w['matchLabels'])))) for w in workloads]

    def fixture(mode):
        strategy = 'full-matrix' if mode == 'full' else 'change-aware'
        scope = build_plan(tam, strategy, deps+[before], deps+[after], tam,
                           selection_rule='relation-endpoints-v1' if mode == 's2' else 'namespace-endpoints-v1')
        probes, attempts = [], []
        for row in scope['selectedRelations']:
            rid = row['relationId']
            item = next(r for r in relations if r['id'] == rid)
            probes.append(dict(id=rid, relationId=rid, source=endpoint(item['source']),
                               destination=endpoint(item['destination']), port=item['port'], protocol='TCP'))
            attempts.append(dict(probeId=rid, number=1, startedAt='2026-01-01T00:00:00Z',
                                 finishedAt='2026-01-01T00:00:03Z',
                                 outcome='timeout' if rid in ('r03', 'r07', 'r08') else 'connected',
                                 reason='Synthetic UI fixture',
                                 checks=dict(workloadsReady=True, listenerVerified=True,
                                             controlsHealthy=True, policySettled=True)))
        return dict(apiVersion=tam['apiVersion'], kind='ObservedAccessMatrix',
                    metadata=dict(runId='ui-example-'+mode, tamSha256=tam_digest(tam)),
                    strategy=strategy, plan=probes, attempts=attempts,
                    config=dict(attempts=1, timeoutSeconds=3, retryIntervalSeconds=1, settleSeconds=5))

    return dict(name='Shop Demo', tam=tam, before=deps+[before], after=deps+[after], baseline=tam,
                samples={m: fixture(m) for m in ('full', 's1', 's2')}, policy=after)
