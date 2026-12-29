"""Evidence for Amazon VPC CNI. No timeouts are converted to DENY here."""
from datetime import datetime
import json
import re
import time

from .core import require
from .dedicated import snapshot
from .runner import RuntimeClient


def check_agents(client):
    def daemon(name):
        obj = client.run(['get', 'ds', name, '-n', 'kube-system', '-o', 'json'])
        s = obj['status']
        desired = s.get('desiredNumberScheduled', 0)
        require(desired > 0 and s.get('numberReady') == s.get('updatedNumberScheduled') == desired
                and s.get('observedGeneration') == obj['metadata']['generation'],
                f'{name} rollout is incomplete')
        return obj
    ds = daemon('aws-node')
    containers = ds['spec']['template']['spec']['containers']
    agents = [c for c in containers if c['name'] == 'aws-eks-nodeagent']
    require(len(agents) == 1 and {'--enable-network-policy=true', '--enable-policy-event-logs=true'}
            <= set(agents[0].get('args', [])), 'Enable NetworkPolicy and policy event logs on aws-node')
    return ds, daemon('netpolguard-events')


def members(client, ds, node_names):
    label = ds['spec']['selector']['matchLabels']
    selector = ','.join(f'{k}={v}' for k, v in label.items())
    items = client.run(['get', 'pods', '-n', 'kube-system', '-l', selector, '-o', 'json'])['items']
    result = {}
    for node in node_names:
        candidates = [p for p in items if p['spec'].get('nodeName') == node
                      and not p['metadata'].get('deletionTimestamp')
                      and any(o.get('controller') and o['uid'] == ds['metadata']['uid']
                              for o in p['metadata'].get('ownerReferences', []))]
        require(len(candidates) == 1, f'Expected one owned DaemonSet Pod on {node}')
        p = candidates[0]
        statuses = p['status'].get('containerStatuses', [])
        require(statuses and all(c['ready'] for c in statuses), 'DaemonSet Pod not ready')
        result[node] = dict(name=p['metadata']['name'], uid=p['metadata']['uid'],
                            restarts={c['name']: c['restartCount'] for c in statuses})
    return result


class VpcClient(RuntimeClient):
    custom_policy_types = ()

    def vpc_barrier(self, frozen, pods):
        require(snapshot(self) == frozen, 'NetworkPolicy or namespace changed')
        nodes = {p['node'] for p in pods}
        agents, readers = [members(self, ds, nodes) for ds in check_agents(self)]
        items = self.run(['get', 'policyendpoints.networking.k8s.aws', '-A', '-o', 'json'])['items']
        revisions = endpoint_state(frozen['policies'], items, pods)
        self.readers = readers
        return [dict(node=n, agent=agents[n], reader=readers[n], policyEndpoints=revisions,
                     endpoints=[dict(podUID=p['uid'], identity=[p['namespace'], p['labels']])
                                for p in sorted(pods, key=lambda p:p['uid']) if p['node'] == n])
                for n in sorted(nodes)]

    def policy_drop(self, source, destination, port, result):
        for attempt in range(3):
            if attempt:
                time.sleep(1)
            for node in sorted({source['node'], destination['node']}):
                reader = self.readers[node]
                lines = self.run(['logs', '-n', 'kube-system', reader['name'], '-c', 'events',
                                  '--since=90s', '--tail=5000'], raw=True)
                for line in lines.splitlines():
                    if matches(line, source, destination, port, result):
                        return dict(provider='aws-vpc', node=node, readerUID=reader['uid'], event=line)
        return None


def matches(line, source, destination, port, result):
    """Only accept a decision for this exact socket within its UTC window."""
    try:
        event = json.loads(line)
        if not isinstance(event, dict):
            return False
        stamp = datetime.fromisoformat(event['ts'].replace('Z', '+00:00'))
        start = datetime.fromisoformat(result['startedAt'])
        end = datetime.fromisoformat(result['endedAt'])
        if 'Verdict' not in event:
            fields = re.fullmatch(
                r'Flow Info: Src IP: (\S+) Src Port: (\d+) Dest IP: (\S+) Dest Port: (\d+) '
                r'Proto (TCP|UDP) Verdict DENY Direction (ingress|egress), Tier NETWORK_POLICY',
                event['msg'])
            if not fields:
                return False
            src, sport, dst, dport, proto, _ = fields.groups()
            event = {'Src IP': src, 'Src Port': int(sport), 'Dest IP': dst,
                     'Dest Port': int(dport), 'Proto': proto, 'Verdict': 'DENY'}
        return (stamp.tzinfo is not None and start <= stamp <= end
                and event['Verdict'] == 'DENY'
                and event['Src IP'] == source['ip'] and event['Dest IP'] == destination['ip']
                and event['Src Port'] == result['sourcePort'] and event['Dest Port'] == port
                and event['Proto'] == result.get('protocol', 'TCP'))
    except (ValueError, KeyError, AttributeError, TypeError):
        return False


def endpoint_state(policies, items, pods):
    """Check controller coverage, not a hardware or dataplane revision."""
    state = {}
    for policy in policies:
        meta = policy['metadata']
        ns = meta['namespace']
        name = meta['name']
        matches = [e for e in items if e['metadata']['namespace'] == ns
                   and e['spec']['policyRef']['name'] == name]
        require(matches, f'Missing PolicyEndpoint for {ns}/{name}')
        require(all(any(o.get('controller') and o.get('kind') == 'NetworkPolicy'
                        and o.get('uid') == meta['uid'] for o in e['metadata'].get('ownerReferences', []))
                    for e in matches), 'Stale PolicyEndpoint owner')
        labels = policy['spec']['podSelector'].get('matchLabels', {})
        addresses = {a['podIP'] for e in matches for a in e['spec'].get('podSelectorEndpoints') or []}
        for p in pods:
            if p['namespace'] == ns and all(p['labels'].get(k) == v for k, v in labels.items()):
                require(p['ip'] in addresses, f"PolicyEndpoint missing {p['name']} for {name}")
        state[meta['uid']] = sorted((e['metadata']['uid'], e['metadata']['resourceVersion']) for e in matches)
    return state
