"""TAM v1alpha1 orchestration around the imported dedicated Cilium backend.

Only explicitly declared relations are measured. Raw evidence is retained;
the legacy comparator is never used for the public result.
"""
from copy import deepcopy
import errno
import uuid

from ..tam import validate_tam
from ..oam import tam_digest, validate_oam
from ..diff import compare
from .core import Flow, ValidationError, require
from .dedicated import dedicated_probe
from .probe import Kubectl
from .controls import validate_controls, measured_socket, qualified



def backend_tam(tam):
    require(not validate_tam(tam), "Invalid TAM v1alpha1")
    endpoints = {w['id']: set() for w in tam['workloads']}
    selected = {}
    for r in tam['relations']:
        endpoints[r['destination']].add((r['port'], r['protocol']))
        selected[Flow(r['source'], r['destination'], r['port'], r['protocol'])] = r['expected'] == 'allow'
    require(bool(selected), "Runtime requires at least one declared relation")
    legacy = {'apiVersion': tam['apiVersion'], 'kind': tam['kind'], 'workloads': [
        {'id': w['id'], 'namespace': w['namespace'], 'podSelector': w['matchLabels'],
         'endpoints': [{'port': p, 'protocol': proto} for p, proto in sorted(endpoints[w['id']])]}
        for w in tam['workloads']], 'allow': [
            {'source': f.source, 'destination': f.destination, 'port': f.port, 'protocol': f.protocol}
            for f, allowed in selected.items() if allowed]}
    return legacy, selected


class RuntimeClient(Kubectl):
    """Resolve controller ownership, and collect source-tool positive controls."""
    def __init__(self, tam, context, kubeconfig=None, controls=None):
        super().__init__(context, kubeconfig)
        self.workloads = {w['id']: w for w in tam['workloads']}
        self.controls = []
        self.control_config = deepcopy(controls)
        self.control_sources, self.sentinels = [], []
        if controls is not None:
            validate_controls(controls, self.workloads)
            require({r['protocol'] for r in tam['relations']} <= set(controls['ports']), 'Missing protocol controls')

    def pods(self, workload):
        records = super().pods(workload)
        w = self.workloads[workload['id']]
        obj = self.run(['get', w['kind'], w['name'], '-n', w['namespace'], '-o', 'json'])
        require(not obj['metadata'].get('deletionTimestamp'), 'Workload is terminating')
        uid = obj['metadata']['uid']
        status, spec = obj.get('status', {}), obj.get('spec', {})
        if w['kind'] != 'Pod':
            require(status.get('observedGeneration', 0) >= obj['metadata'].get('generation', 1), 'Controller has not observed generation')
            desired = status.get('desiredNumberScheduled', 0) if w['kind'] == 'DaemonSet' else spec.get('replicas', 1)
            require(desired > 0 and len(records) == desired, 'Incomplete controller inventory')
            keys = ('numberReady', 'updatedNumberScheduled') if w['kind'] == 'DaemonSet' else ('readyReplicas', 'updatedReplicas')
            require(all(status.get(k, 0) == desired for k in keys), 'Controller rollout incomplete')
            if w['kind'] == 'StatefulSet':
                require(status.get('currentRevision') == status.get('updateRevision'), 'StatefulSet revision differs')
        for record in records:
            raw = self.run(['get', 'pod', record['name'], '-n', record['namespace'], '-o', 'json'])
            require(raw['metadata']['uid'] == record['uid'], 'Pod replaced during resolution')
            require(raw['metadata'].get('labels', {}) == record['labels'],
                    'Pod labels changed during resolution')
            require(not raw['metadata'].get('deletionTimestamp'), 'Pod terminating during resolution')
            live = raw.get('status', {})
            require(live.get('phase') == 'Running' and any(
                c.get('type') == 'Ready' and c.get('status') == 'True'
                for c in live.get('conditions') or []), 'Pod lost readiness during resolution')
            require(live.get('podIP') == record['ip'], 'Pod IP changed during resolution')
            restarts = {c['name']: c.get('restartCount', 0) for c in live.get('containerStatuses') or []}
            require(restarts == record['restarts'], 'Pod restart counts changed during resolution')
            if w['kind'] == 'Pod':
                require(record['uid'] == uid, 'Selector matches a different Pod')
                continue
            owners = [o for o in raw['metadata'].get('ownerReferences', []) if o.get('controller')]
            require(len(owners) == 1, 'Missing controller owner')
            owner = owners[0]
            if w['kind'] == 'Deployment':
                require(owner['kind'] == 'ReplicaSet', 'Deployment Pod must be owned by ReplicaSet')
                rs = self.run(['get', 'replicaset', owner['name'], '-n', w['namespace'], '-o', 'json'])
                require(rs['metadata']['uid'] == owner['uid'], 'ReplicaSet UID changed')
                owners = [o for o in rs['metadata'].get('ownerReferences', []) if o.get('controller')]
                require(len(owners) == 1, 'Missing Deployment owner')
                owner = owners[0]
            require(owner['kind'] == w['kind'] and owner['uid'] == uid and owner['name'] == w['name'], 'Selector includes a different workload')
        return records

    def requires_control_source(self, workload):
        return bool(self.control_config and self.control_config['listenerSource'] == workload)

    def prepare_controls(self, sources):
        if not self.control_config:
            return []
        self.control_sources = sources[self.control_config['listenerSource']]
        self.sentinels = Kubectl.pods(self, self.control_config['sentinel'])
        require(len(self.sentinels) == 1 and bool(self.control_sources), 'Expected one sentinel and a listener source')
        return self.sentinels

    def verify_controls(self):
        if self.control_config:
            require(Kubectl.pods(self, self.control_config['sentinel']) == self.sentinels, 'Sentinel changed during measurement')

    def verify_probe_safety(self, originals, sources, run_id):
        records = []
        slices = self.run(['get', 'endpointslices', '-A', '-o', 'json'])['items']
        for workload, probes in sources.items():
            for probe in probes:
                raw = self.run(['get', 'pod', probe['name'], '-n', probe['namespace'], '-o', 'json'])
                require(raw['metadata']['annotations'].get('netpolguard.io/probe-run') == run_id, 'Probe ownership marker changed')
                owners = raw['metadata'].get('ownerReferences', [])
                original = next((p for p in originals[workload] if any(o.get('uid') == p['uid'] and o.get('controller') for o in owners)), None)
                require(original is not None, 'Probe owner differs from original source')
                require(all(probe[k] == original[k] for k in ('namespace', 'node', 'labels')), 'Probe source identity changed')
                require(len(raw['spec']['containers']) == 1 and not raw['spec'].get('hostNetwork')
                        and not raw['spec'].get('initContainers') and not raw['spec'].get('ephemeralContainers'),
                        'Injected sidecar or host network unsupported')
                endpoints = []
                for group in slices:
                    if group['metadata']['namespace'] != probe['namespace']:
                        continue
                    entries = group.get('endpoints', [])
                    if entries is None:  # Empty EndpointSlice returned by Kubernetes.
                        continue
                    require(isinstance(entries, list), 'Invalid EndpointSlice entries')
                    for endpoint in entries:
                        require(isinstance(endpoint, dict), 'Invalid EndpointSlice endpoint')
                        ref = endpoint.get('targetRef')
                        addresses = endpoint.get('addresses', [])
                        require((ref is None or isinstance(ref, dict)) and isinstance(addresses, list),
                                'Invalid EndpointSlice identity')
                        if (ref or {}).get('uid') != probe['uid'] and probe['ip'] not in addresses:
                            continue
                        conditions = endpoint.get('conditions')
                        require(isinstance(conditions, dict) and conditions.get('ready') is False,
                                'Probe may be published as a ready Service endpoint')
                        # Older snapshots may omit serving. Preserve absence instead of inferring False.
                        require('serving' not in conditions or conditions['serving'] is False,
                                'Probe may be a serving Service endpoint')
                        endpoints.append({'slice': group['metadata']['name'], 'conditions': conditions})
                records.append({'probeUID': probe['uid'], 'originalUID': original['uid'],
                                'sameLabelsNamespaceNode': True, 'readyServiceMember': False, 'endpointSlices': endpoints})
        return records

    def tcp(self, source, destination, port, timeout, container):
        return measured_socket(self, source, destination, port, timeout, container, 'TCP')

    def transport(self, source, destination, port, timeout, container, protocol):
        return measured_socket(self, source, destination, port, timeout, container, protocol)


def identity(pod):
    return {**{k: deepcopy(pod[k]) for k in ('namespace', 'uid', 'ip', 'node', 'labels')}, 'pod': pod['name']}


def to_oam(tam, evidence, config, *, relation_ids=None, strategy="full-matrix"):
    """Build plan from inventory, not successful samples; unknown checks stay false."""
    oam = {'apiVersion': tam['apiVersion'], 'kind': 'ObservedAccessMatrix',
           'metadata': {'runId': 'run-' + evidence['runId'], 'tamSha256': tam_digest(tam)},
           'strategy': strategy, 'config': config, 'plan': [], 'attempts': []}
    sources, targets = evidence.get('sourceInventory', {}), evidence.get('originalInventory', {})
    samples = evidence.get('samples', [])
    ready = evidence.get('inventoryStable') is True and not evidence.get('stabilityError')
    settled = bool(evidence.get('barrierBefore')) and evidence.get('barrierBefore') == evidence.get('barrierAfter') and ready
    for r in tam['relations']:
        if relation_ids is not None and r['id'] not in relation_ids:
            continue
        for source in sources.get(r['source'], []):
            for dest in targets.get(r['destination'], []):
                pid = 'probe-' + str(len(oam['plan']) + 1)
                oam['plan'].append({'id': pid, 'relationId': r['id'], 'source': identity(source),
                                    'destination': identity(dest), 'port': r['port'], 'protocol': r['protocol']})
                for sample in samples:
                    if not (sample['source'] == r['source'] and sample['destination'] == r['destination']
                            and sample['port'] == r['port'] and sample['protocol'] == r['protocol']
                            and sample['sourcePod'] == source['uid'] and sample['destinationPod'] == dest['uid']):
                        continue
                    # Execution errors without transport timestamps are missing
                    # observations, never fabricated timed socket attempts.
                    if not sample.get('startedAt') or not sample.get('endedAt'):
                        continue
                    raw = sample.get('rawOutcome', sample['outcome'])
                    outcome = {'connected': 'connected' if r['protocol'] == 'TCP' else 'response',
                               'timeout': 'timeout', 'socket-error': 'refused' if sample.get('errno') in (errno.ECONNREFUSED, 111, 10061) else 'error'}.get(raw, 'error')
                    listener, network = qualified(sample)
                    checks = {'workloadsReady': ready, 'policySettled': settled,
                              'controlsHealthy': network,
                              'listenerVerified': listener}
                    oam['attempts'].append({'probeId': pid, 'number': sample['attempt'],
                        'startedAt': sample['startedAt'], 'finishedAt': sample['endedAt'], 'outcome': outcome,
                        'reason': sample.get('message') or raw, 'checks': checks})
    require(not validate_oam(oam, tam), 'Produced OAM failed validation')
    return oam


def run(tam, client, context, *, attempts=3, timeout=2, wait_timeout=180, interval=2, trial_interval=1, evidence=None, relation_ids=None, strategy="full-matrix", allowed_namespaces=None, max_probe_pods=100, max_measurement_attempts=10000, max_total_attempts=60000, probe_cpu_limit="100m", scope_check=None):
    require(probe_cpu_limit in ('100m', '500m', '1000m'), 'Unsupported probe CPU limit')
    require(type(attempts) is int and 1 <= attempts <= 5, 'Runtime supports attempts 1..5')
    require(0 < timeout <= 30 and 0 < wait_timeout <= 1800 and 0 < interval <= 30
            and 0 <= trial_interval <= 30, 'Unsupported timeout/retry settings')
    legacy, selected = backend_tam(tam)
    require(strategy in ('full-matrix', 'change-aware'), 'Unsupported strategy')
    all_ids = {r['id'] for r in tam['relations']}
    require(relation_ids is None or isinstance(relation_ids, (list, tuple, set)), 'Invalid relation selection')
    require(relation_ids is None or all(isinstance(x, str) for x in relation_ids), 'Invalid relation ID')
    chosen = all_ids if relation_ids is None else set(relation_ids)
    require(chosen <= all_ids, 'Unknown selected relation')
    require(strategy != 'full-matrix' or chosen == all_ids, 'Full-matrix must select all relations')
    flows = {Flow(r['source'], r['destination'], r['port'], r['protocol'])
             for r in tam['relations'] if r['id'] in chosen}
    selected = {f: value for f, value in selected.items() if f in flows}
    evidence = evidence if evidence is not None else {}
    evidence['selection'] = {'strategy': strategy, 'relationIds': sorted(chosen), 'tamSha256': tam_digest(tam)}
    evidence['effectiveConfig'] = {'attempts': attempts, 'timeoutSeconds': timeout,
        'retryIntervalSeconds': trial_interval, 'settleSeconds': 0,
        'readinessTimeoutSeconds': wait_timeout, 'readinessPollSeconds': interval, 'probeCpuLimit': probe_cpu_limit}
    # Dedicated backend validates its bounds before any Kubernetes mutation.
    try:
        if selected:
            dedicated_probe(legacy, client, context, attempts=attempts, timeout=timeout,
                            wait_timeout=wait_timeout, interval=interval, trial_interval=trial_interval,
                            selected=selected, evidence=evidence, allowed_namespaces=allowed_namespaces,
                            max_probe_pods=max_probe_pods, max_measurement_attempts=max_measurement_attempts,
                            max_total_attempts=max_total_attempts, probe_cpu_limit=probe_cpu_limit,
                            scope_check=scope_check)
        else:
            if scope_check is not None:
                from .safety import validate_scope
                validate_scope(legacy, allowed_namespaces, getattr(client, 'control_config', None))
                inventory = {w['id']: client.pods(w) for w in legacy['workloads']}
                evidence['emptyScopeInventory'] = inventory
                scope_check(inventory)
            evidence.update(status='not-run', reason='empty-logical-plan')
    except ValidationError as exc:
        evidence.update(status='failed', error=str(exc))
    evidence.setdefault('runId', uuid.uuid4().hex)
    evidence['sourceControls'] = deepcopy(getattr(client, 'controls', []))
    config = {k: evidence['effectiveConfig'][k] for k in ('attempts', 'timeoutSeconds', 'retryIntervalSeconds', 'settleSeconds')}
    import time
    diff_start = time.monotonic()
    oam = to_oam(tam, evidence, config, relation_ids=chosen, strategy=strategy)
    report = compare(tam, oam)
    evidence.setdefault("stageSeconds", {})["oamAndDiff"] = time.monotonic() - diff_start
    # Connectivity result remains byte-for-byte replayable via compare().
    # Lifecycle failure changes only the process/orchestration outcome.
    code = report['exitCode']
    if evidence.get('status') != 'complete' and code == 0:
        code = 3
    report['runtimeStatus'] = evidence.get('status')
    report['orchestration'] = {'status': evidence.get('status'), 'exitCode': code,
                               'connectivityExitCode': report['exitCode']}
    report['executionMode'] = 'runtime'
    report['runtimeExecuted'] = bool(evidence.get('samples'))
    return oam, report, evidence
