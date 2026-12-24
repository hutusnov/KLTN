"""Experiment lifecycle. Missing evidence, rollback errors and partial observations never pass."""
from copy import deepcopy
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import hashlib
import importlib.metadata
import json
from pathlib import Path
import random
import shutil
import subprocess
import sys
import threading
import time
import uuid

from netpolguard.diff import compare, render_markdown
from netpolguard.mutations.corpus import apply_mutation, digest, resource_key
from netpolguard.mutations.scoring import score_case
from netpolguard.oam import tam_digest, validate_oam
from netpolguard.tam import validate_tam
from netpolguard.runtime.controls import validate_controls
from netpolguard.runtime.core import ValidationError, require
from netpolguard.runtime.dedicated import translate
from netpolguard.runtime.runner import RuntimeClient, run


def now():
    return datetime.now(timezone.utc).isoformat()


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def memory_mi(value):
    value = str(value)
    for suffix, factor in [('Gi', 1024), ('Mi', 1), ('Ki', 1 / 1024), ('G', 1e9 / 1048576), ('M', 1e6 / 1048576), ('K', 1e3 / 1048576)]:
        if value.endswith(suffix):
            return float(value[:-len(suffix)]) * factor
    return float(value) / 1048576


def cpu_milli(value):
    """Handle the whole-core and millicore quantities used by our fixtures."""
    text = str(value)
    try:
        amount = Decimal(text[:-1]) if text.endswith('m') else Decimal(text) * 1000
    except InvalidOperation as exc:
        raise ValidationError('Unsupported CPU request') from exc
    require(amount.is_finite() and 0 <= amount <= 2**63 - 1 and amount == amount.to_integral_value(),
            'Unsupported CPU request')
    return int(amount)


def pod_request(spec, resource='memory'):
    parse = {'cpu': cpu_milli, 'memory': memory_mi}[resource]

    def request(container):
        values = container.get('resources', {})
        default = values.get('limits', {}).get(resource, 0)
        return parse(values.get('requests', {}).get(resource, default))

    # Earlier restartable init containers remain active in subsequent phases.
    persistent = peak = 0
    for container in spec.get('initContainers', []):
        quantity = request(container)
        peak = max(peak, persistent + quantity)
        if container.get('restartPolicy') == 'Always':
            persistent += quantity
    steady = persistent + sum(request(c) for c in spec.get('containers', []))
    demand = max(steady, peak, request(spec))
    return demand + parse(spec.get('overhead', {}).get(resource, 0))


def full_matrix_demand(app, tam, controls):
    """Count each source replica once, including the listener control source."""
    workloads = {w['id']: w for w in tam['workloads']}
    validate_controls(controls, workloads)
    deployments = {(d['metadata']['namespace'], d['metadata']['name']): d['spec']
                   for d in app if d['kind'] == 'Deployment'}
    counts = {}
    for wid, w in workloads.items():
        key = (w['namespace'], w['name'])
        require(w['kind'] == 'Deployment' and key in deployments, 'Missing Deployment for ' + wid)
        spec = deployments[key]
        labels = spec['template']['metadata'].get('labels', {})
        require(all(labels.get(k) == v for k, v in w['matchLabels'].items()), 'Deployment labels differ: ' + wid)
        count = spec.get('replicas', 1)
        require(type(count) is int and count > 0, 'Invalid Deployment replicas: ' + wid)
        counts[wid] = count
    sources = {r['source'] for r in tam['relations']} | {controls['listenerSource']}
    probes = sum(counts[s] for s in sources)
    pairs = sum(counts[r['source']] * counts[r['destination']] for r in tam['relations'])
    return probes, pairs


def eligible_nodes(nodes):
    return [n for n in nodes['items'] if not n.get('spec', {}).get('unschedulable')
             and not any(t['effect'] in ('NoSchedule', 'NoExecute') for t in n.get('spec', {}).get('taints', []))
             and any(c['type'] == 'Ready' and c['status'] == 'True' for c in n['status']['conditions'])]


def probe_placement(nodes, pods, app, tam, controls):
    """Check node-local requests after rollout, before creating dedicated probes."""
    return concurrent_probe_placement(nodes, pods, [(app, tam, controls)])


def concurrent_probe_placement(nodes, pods, applications):
    """Charge resident Pods once and sum simultaneous probes on each node."""
    active = [p for p in pods['items'] if p.get('status', {}).get('phase') not in ('Succeeded', 'Failed')]
    available = {n['metadata']['name']: n['status']['allocatable'] for n in eligible_nodes(nodes)}
    by_node, seen = {}, set()
    expected = 0
    for app, tam, controls in applications:
        count, _ = full_matrix_demand(app, tam, controls)
        expected += count
        sources = {r['source'] for r in tam['relations']} | {controls['listenerSource']}
        replicas = {(d['metadata']['namespace'], d['metadata']['name']): d['spec'].get('replicas', 1)
                    for d in app if d['kind'] == 'Deployment'}
        for w in tam['workloads']:
            if w['id'] not in sources:
                continue
            matched = [p for p in active if p['metadata']['namespace'] == w['namespace']
                       and all(p['metadata'].get('labels', {}).get(k) == v for k, v in w['matchLabels'].items())]
            require(len(matched) == replicas[w['namespace'], w['name']], 'Unexpected source count: ' + w['id'])
            for pod in matched:
                uid, node = pod['metadata']['uid'], pod['spec'].get('nodeName')
                require(uid and uid not in seen and node and not pod['metadata'].get('deletionTimestamp'),
                        'Overlapping, terminating or unassigned source: ' + w['id'])
                seen.add(uid)
                by_node[node] = by_node.get(node, 0) + 1
    require(len(seen) == expected, 'Incomplete source placement')
    result = {'passed': True, 'probePods': expected, 'nodes': {}}
    for node, count in sorted(by_node.items()):
        resident = [p['spec'] for p in active if p['spec'].get('nodeName') == node]
        limits = available.get(node)
        row = {'eligible': limits is not None, 'probePods': count, 'occupiedPods': len(resident)}
        if limits is not None:
            cpu = sum(pod_request(spec, 'cpu') for spec in resident)
            memory = sum(pod_request(spec) for spec in resident)
            row.update(podShortfall=max(0, len(resident) + count - int(limits['pods'])),
                       cpuShortfallMilli=max(0, cpu + count * 5 - cpu_milli(limits['cpu'])),
                       memoryShortfallMi=max(0, memory + count * 16 - memory_mi(limits['memory'])))
        row['passed'] = row['eligible'] and not any(row[k] for k in (
            'podShortfall', 'cpuShortfallMilli', 'memoryShortfallMi'))
        result['nodes'][node] = row
        result['passed'] &= row['passed']
    return result


def resource_preflight(nodes, pods, app, tam, headroom, *, controls):
    # The benchmark Deployments carry no tolerations for dedicated nodes.
    ready = eligible_nodes(nodes)
    excluded = {n['metadata']['name'] for n in nodes['items'] if n not in ready and n.get('metadata', {}).get('name')}
    active = [p for p in pods['items'] if p.get('status', {}).get('phase') not in ('Succeeded', 'Failed')
              and p['spec'].get('nodeName') not in excluded]
    capacity = sum(memory_mi(n['status']['allocatable']['memory']) for n in ready)
    used = sum(pod_request(p['spec']) for p in active)
    pod_capacity = sum(int(n['status']['allocatable']['pods']) for n in ready)
    result = resource_bound(app, tam, headroom, controls=controls, capacity=capacity, used=used,
                          existing_pods=len(active), pod_capacity=pod_capacity, ready=bool(ready))
    cpu_capacity = sum(cpu_milli(n['status']['allocatable'].get('cpu', 0)) for n in ready)
    cpu_used = sum(pod_request(p['spec'], 'cpu') for p in active)
    cpu_app = sum(pod_request(d['spec']['template']['spec'], 'cpu') * d['spec'].get('replicas', 1)
                  for d in app if d['kind'] == 'Deployment')
    cpu_probes = result['probePods'] * 5
    cpu_gap = max(0, cpu_used + cpu_app + cpu_probes - cpu_capacity)
    result.update(excludedNodes=sorted(excluded), allocatableCpuMilli=cpu_capacity, existingCpuMilli=cpu_used,
                  applicationCpuMilli=cpu_app, probeCpuMilli=cpu_probes,
                  requiredAdditionalCpuMilli=cpu_app + cpu_probes, cpuShortfallMilli=cpu_gap)
    result['passed'] = result['passed'] and not cpu_gap
    return result


def resource_bound(app, tam, headroom, *, controls, capacity, used, existing_pods, pod_capacity, ready):
    """Aggregate memory and Pod bound shared by live preflight and offline replay."""
    required = sum(pod_request(d['spec']['template']['spec']) * d['spec'].get('replicas', 1) for d in app if d['kind'] == 'Deployment')
    probe_count, pairs = full_matrix_demand(app, tam, controls)
    new_pods = sum(d['spec'].get('replicas', 1) for d in app if d['kind'] == 'Deployment') + probe_count
    needed = required + probe_count * 16 + headroom
    return {'passed': ready and needed <= capacity - used and existing_pods + new_pods <= pod_capacity,
            'allocatableMi': capacity, 'existingRequestsMi': used, 'applicationRequestsMi': required,
            'probePods': probe_count, 'plannedPodPairs': pairs,
            'podShortfall': max(0, existing_pods + new_pods - pod_capacity),
            'memoryShortfallMi': max(0, used + needed - capacity),
            'probeRequestsMi': probe_count * 16, 'headroomMi': headroom, 'requiredAdditionalMi': needed,
            'existingPods': existing_pods, 'additionalPods': new_pods, 'podCapacity': pod_capacity,
            'limit': 'Necessary aggregate scheduling bound, not a sufficient multi-node placement or working-set guarantee. Rollout and runtime checks remain required.'}


def validate_bundle(folder):
    hashes = read(folder / 'bundle-hashes.json')
    required = {'app.json', 'baseline.json', 'control-policies.json', 'tam.json', 'controls.json', 'cases.json', 'profile.json', 'inventory.json', 'connectivity.json'}
    require(required <= set(hashes), 'Incomplete bundle hash manifest')
    for name, sha in hashes.items():
        require(Path(name).name == name, 'Invalid bundle path')
        require(hashlib.sha256((folder / name).read_bytes()).hexdigest() == sha, 'Bundle digest mismatch: ' + name)
    data = {name[:-5]: read(folder / name) for name in required}
    tam, profile = data['tam'], data['profile']
    require(not validate_tam(tam), 'Invalid TAM')
    ns = profile['namespace']
    require(ns.startswith('kltn-s4-') and len(ns) <= 63, 'Expected isolated S4 namespace')
    for group in ('app', 'baseline', 'control-policies'):
        keys = []
        for obj in data[group]['items']:
            require(obj['kind'] in ('Deployment', 'Service', 'ServiceAccount', 'ConfigMap', 'NetworkPolicy'), 'Unsupported or cluster-scoped bundle resource')
            require(obj['metadata'].get('namespace') == ns, 'Resource escapes experiment namespace')
            keys.append(resource_key(obj))
            if group != 'app':
                require(obj['kind'] == 'NetworkPolicy', 'Policy snapshot contains non-policy object')
                translate(obj)
        require(len(set(keys)) == len(keys), 'Duplicated bundle resources')
    all_keys = [resource_key(o) for group in ('app', 'baseline', 'control-policies') for o in data[group]['items']]
    require(len(set(all_keys)) == len(all_keys), 'Overlapping application/control/policy resources')
    require(all(w['namespace'] == ns for w in tam['workloads']), 'TAM escapes namespace')
    for d in data['app']['items']:
        if d['kind'] == 'Deployment':
            spec = d['spec']['template']['spec']
            require(not spec.get('hostNetwork') and not spec.get('hostPID') and not spec.get('hostIPC'), 'Host namespace unsupported')
            require(all('@sha256:' in c['image'] for c in spec['containers']), 'Unpinned image')
    ids = []
    for case in data['cases']:
        ids.append(case['id'])
        require(case['id'] and Path(case['id']).name == case['id'] and case['id'] not in ('.', '..'), 'Invalid case ID')
        compile_mutant(data['baseline']['items'], tam, case, ns)
    require(len(ids) == len(set(ids)), 'Duplicate case ID')
    return data


def compile_mutant(baseline, tam, case, namespace):
    require(case['baselineSha256'] == digest(baseline) and case['tamSha256'] == tam_digest(tam), 'Case input digest mismatch')
    require(case['expected']['apiValid'] is True, 'This runner accepts valid policy cases only; invalid API controls need a separate dry-run cohort')
    require(set(case['expected']['labels']) == {r['id'] for r in tam['relations']}, 'Incomplete expected labels')
    after = apply_mutation(baseline, case['mutation'])
    require(digest(after) == case['afterSha256'], 'Mutant digest mismatch')
    for obj in after:
        require(obj['kind'] == 'NetworkPolicy' and obj['metadata']['namespace'] == namespace and not obj['metadata']['name'].startswith('npg-'), 'Mutation escapes application policy scope')
        translate(obj)
    return after


def canonical_policy(obj):
    # Normalize API defaults semantically while retaining exact live UID separately.
    return {'key': resource_key(obj), 'rule': translate(obj)}


def qualified_result(tam, oam, report, evidence, *, baseline=False):
    if validate_oam(oam, tam):
        return False
    replay = compare(tam, oam)
    if any(report.get(k) != v for k, v in replay.items()):
        return False
    if evidence.get('status') != 'complete' or report.get('orchestration', {}).get('exitCode') != replay['exitCode']:
        return False
    rows = replay.get('relations', [])
    complete = len(rows) == len(tam['relations']) and all(r['classification'] in ('match', 'over-permission', 'under-permission') for r in rows)
    return complete and (not baseline or replay['exitCode'] == 0 and all(r['classification'] == 'match' for r in rows))


class Recorder:
    def __init__(self, output):
        self.output, self.lock, self.sequence = output, threading.Lock(), 0
        output.mkdir(parents=True, exist_ok=True)

    def execute(self, command, *, stdin=None, timeout=60, check=True):
        with self.lock:
            self.sequence += 1
            number = self.sequence
        record = {'command': command, 'stdin': stdin, 'startedAt': now()}
        start = time.monotonic()
        try:
            result = subprocess.run(command, input=stdin, capture_output=True, text=True, encoding='utf-8', timeout=timeout)
            record.update(stdout=result.stdout, stderr=result.stderr, exitCode=result.returncode)
        except (OSError, subprocess.TimeoutExpired) as exc:
            record.update(error=str(exc), exitCode=None)
            for name in ('stdout', 'stderr'):
                value = getattr(exc, name, None)
                record[name] = value.decode('utf-8', errors='replace') if isinstance(value, bytes) else value
            raise ValidationError('Command failed/timed out; raw record retained') from exc
        finally:
            record.update(finishedAt=now(), durationSeconds=time.monotonic() - start)
            save(self.output / ('%06d.json' % number), record)
        if check and result.returncode:
            raise ValidationError('Command exit %s: %s' % (result.returncode, result.stderr[-2000:]))
        return result


class RecordedClient(RuntimeClient):
    def __init__(self, *args, recorder, **kwargs):
        super().__init__(*args, **kwargs)
        self.recorder = recorder

    def run(self, args, timeout=30, ndjson=False, raw=False):
        stdin = None
        if args[0] == 'create' and '-f' in args:
            # Keep the exact submitted probe manifest, including experiment resources.
            # Namespace, labels, owner, readiness gate and image remain backend-owned.
            args = list(args)
            index = args.index('-f') + 1
            manifest = read(Path(args[index]))
            require(manifest['kind'] == 'Pod' and manifest['metadata'].get('annotations', {}).get('netpolguard.io/probe-run'), 'Unexpected runtime create')
            stdin, args[index] = json.dumps(manifest), '-'
        result = self.recorder.execute(self.prefix + args, timeout=timeout, stdin=stdin)
        if raw:
            return result.stdout
        try:
            return [json.loads(line) for line in result.stdout.splitlines() if line.strip()] if ndjson else json.loads(result.stdout)
        except json.JSONDecodeError as exc:
            raise ValidationError('Invalid JSON from kubectl; raw retained') from exc


class Experiment:
    def __init__(self, bundle, output, context, kubeconfig, *, repeats=3, attempts=1, seed=20261020, cases=None, wait_timeout=300, probe_cpu_limit='1000m'):
        require(type(repeats) is int and repeats >= 1 and type(attempts) is int and 1 <= attempts <= 5, 'Invalid repeat/attempt count')
        require(type(wait_timeout) is int and 0 < wait_timeout <= 1800, 'Invalid readiness timeout')
        self.bundle, self.out = Path(bundle).resolve(), Path(output).resolve()
        self.data = validate_bundle(self.bundle)
        self.out.mkdir(parents=True, exist_ok=False)
        shutil.copytree(self.bundle, self.out / 'inputs')
        for name in ('source-lock.json', 'image-lock.json'):
            if (self.bundle.parent / name).is_file():
                (self.out / 'provenance').mkdir(exist_ok=True)
                shutil.copyfile(self.bundle.parent / name, self.out / 'provenance' / name)
        self.record = Recorder(self.out / 'raw/commands')
        self.kube = ['kubectl', '--context', context, '--kubeconfig', str(Path(kubeconfig).resolve())]
        self.context, self.kubeconfig = context, kubeconfig
        self.ns = self.data['profile']['namespace']
        self.run_id, self.namespace_uid = uuid.uuid4().hex, None
        self.creation_attempted = False
        self.repeats, self.attempts, self.seed, self.wait_timeout = repeats, attempts, seed, wait_timeout
        require(probe_cpu_limit in ('100m', '500m', '1000m'), 'Unsupported probe CPU limit')
        self.probe_cpu_limit = probe_cpu_limit
        requested = set(cases) if cases is not None else {c['id'] for c in self.data['cases']}
        require(requested <= {c['id'] for c in self.data['cases']}, 'Unknown requested case')
        self.cases = [c for c in self.data['cases'] if c['id'] in requested]
        random.Random(seed).shuffle(self.cases)
        self.summary = {'runId': self.run_id, 'application': self.data['profile']['name'], 'startedAt': now(),
                        'status': 'running', 'baselineAccepted': False, 'caseOrder': [c['id'] for c in self.cases],
                        'baselineRuns': [], 'cases': [], 'cleanup': None, 'mainEvaluationEligible': False,
                        'measurementMode': 'canonical-runtime/full-matrix', 'diagnosticOnly': True}
        save(self.out / 'configuration.json', {'context': context, 'namespace': self.ns, 'repeats': repeats, 'attempts': attempts,
             'seed': seed, 'waitTimeoutSeconds': wait_timeout, 'caseOrder': self.summary['caseOrder'], 'tamSha256': tam_digest(self.data['tam']),
             'timeoutSeconds': 1, 'trialIntervalSeconds': 0.2, 'labelReview': 'pending', 'sourceCommit': self.data['profile']['sourceCommit']})
        save(self.out / 'probe-resources.json', {'cpuRequest': '5m', 'cpuLimit': probe_cpu_limit, 'memoryRequest': '16Mi', 'memoryLimit': '64Mi',
             'scope': 'Dedicated probe Pods only. Do not compare wall-clock cost with runs using another resource profile.'})
        source = Path(__file__).resolve().parents[1]
        shutil.copytree(source, self.out / 'source/netpolguard', ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        save(self.out / 'source-hashes.json', {p.relative_to(self.out / 'source').as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in (self.out / 'source').rglob('*') if p.is_file()})
        save(self.out / 'environment.json', {'python': sys.version, 'platform': sys.platform,
             'packages': {name: importlib.metadata.version(name) for name in ('PyYAML', 'jsonschema')},
             'runtimeApi': 'netpolguard.runtime.runner.run', 'contract': 'netpolguard/v1alpha1'})

    def kubectl(self, args, **kwargs):
        return self.record.execute(self.kube + args, **kwargs)

    def get(self, args):
        return json.loads(self.kubectl(args + ['-o', 'json']).stdout)

    def apply(self, items, dry_run=False):
        return self.kubectl(['apply', '-f', '-', '-o', 'json'] + (['--dry-run=server'] if dry_run else []), stdin=json.dumps({'apiVersion': 'v1', 'kind': 'List', 'items': items}), timeout=120)

    def owned(self):
        obj = self.get(['get', 'namespace', self.ns])
        require(obj['metadata']['uid'] == self.namespace_uid and obj['metadata']['annotations'].get('netpolguard.io/experiment-run') == self.run_id, 'Namespace ownership changed; stop mutation/cleanup')

    def set_policies(self, desired, previous):
        self.owned()
        live = self.get(['get', 'networkpolicy', '-n', self.ns])['items']
        controls = self.data['control-policies']['items']
        expected = {resource_key(p): canonical_policy(p) for p in previous + controls}
        actual = {resource_key(p): canonical_policy(p) for p in live}
        require(expected == actual, 'Live policies differ from guarded previous snapshot')
        self.apply(desired, dry_run=True)
        old = {resource_key(p): p for p in previous}
        new = {resource_key(p): p for p in desired}
        for key in sorted(set(old) - set(new)):
            self.kubectl(['delete', 'networkpolicy', old[key]['metadata']['name'], '-n', self.ns, '--wait=true', '--timeout=30s'])
        changed = [p for key, p in new.items() if old.get(key) != p]
        if changed:
            self.apply(changed)
        live_after = self.get(['get', 'networkpolicy', '-n', self.ns])['items']
        require({resource_key(p): canonical_policy(p) for p in desired + controls} == {resource_key(p): canonical_policy(p) for p in live_after}, 'Policy apply readback mismatch')

    def measure(self, name, baseline=False):
        self.owned()
        dest = self.out / 'raw' / name
        dest.mkdir(parents=True, exist_ok=False)
        tam = self.data['tam']
        evidence = {}
        started = time.monotonic()
        try:
            client = RecordedClient(tam, self.context, self.kubeconfig, controls=self.data['controls'], recorder=self.record)
            oam, report, evidence = run(tam, client, self.context, attempts=self.attempts, timeout=1, wait_timeout=self.wait_timeout,
                                       interval=2, trial_interval=0.2, evidence=evidence, probe_cpu_limit=self.probe_cpu_limit)
            for key, value in [('tam', tam), ('oam', oam), ('report', report)]:
                save(dest / (key + '.json'), value)
            (dest / 'report.md').write_text(render_markdown(report, evidence=evidence), encoding='utf-8')
            valid = qualified_result(tam, oam, report, evidence, baseline=baseline)
            result = {'artifact': dest.relative_to(self.out).as_posix(), 'qualified': valid, 'exitCode': report['orchestration']['exitCode'],
                      'durationSeconds': time.monotonic() - started, 'mainAttempts': len(oam['attempts']), 'plannedProbes': len(oam['plan']),
                      'classifications': {label: sum(r['classification'] == label for r in report['relations']) for label in ('match', 'over-permission', 'under-permission', 'inconclusive', 'untested')}}
            return result, report
        finally:
            save(dest / 'evidence.json', evidence)

    def execute(self):
        baseline = self.data['baseline']['items']
        try:
            self.kubectl(['version', '-o', 'json'])
            nodes, pods = self.get(['get', 'nodes']), self.get(['get', 'pods', '-A'])
            resources = resource_preflight(nodes, pods, self.data['app']['items'], self.data['tam'], self.data['profile']['minimumHeadroomMi'],
                                           controls=self.data['controls'])
            save(self.out / 'preflight-resources.json', resources)
            require(resources['passed'], 'Insufficient aggregate CPU, memory or Pod capacity; application was not deployed')
            require(not self.get(['get', 'namespace', '--field-selector', 'metadata.name=' + self.ns])['items'], 'Namespace already exists; refusing adoption')
            namespace = {'apiVersion': 'v1', 'kind': 'Namespace', 'metadata': {'name': self.ns, 'annotations': {'netpolguard.io/experiment-run': self.run_id}}}
            self.creation_attempted = True
            created = self.kubectl(['create', '-f', '-', '-o', 'json'], stdin=json.dumps(namespace))
            self.namespace_uid = json.loads(created.stdout)['metadata']['uid']
            save(self.out / 'namespace-ownership.json', {'namespace': self.ns, 'uid': self.namespace_uid, 'runId': self.run_id})
            self.apply(self.data['app']['items'], dry_run=True)
            self.apply(self.data['control-policies']['items'] + baseline, dry_run=True)
            self.apply(self.data['control-policies']['items'] + baseline)
            self.apply(self.data['app']['items'])
            self.kubectl(['rollout', 'status', 'deployment', '-n', self.ns, '--timeout=' + str(self.wait_timeout) + 's'], timeout=self.wait_timeout + 30)
            save(self.out / 'live-inventory.json', self.get(['get', 'pods,services,deployments,endpointslices', '-n', self.ns]))
            placement = probe_placement(self.get(['get', 'nodes']), self.get(['get', 'pods', '-A']),
                                        self.data['app']['items'], self.data['tam'], self.data['controls'])
            save(self.out / 'preflight-probe-placement.json', placement)
            require(placement['passed'], 'Insufficient node-local capacity for dedicated probes')
            for index in range(self.repeats):
                # Independently create probe Pods and freeze a fresh revision/inventory each run.
                result, _ = self.measure('baseline-%02d' % (index + 1), baseline=True)
                self.summary['baselineRuns'].append(result)
                require(result['qualified'], 'Baseline OAM does not fully match TAM; mutations are gated')
            self.summary['baselineAccepted'] = self.repeats >= 3
            for case in self.cases:
                row = {'id': case['id'], 'passed': False}
                self.summary['cases'].append(row)
                result, _ = self.measure(case['id'] + '/before', baseline=True)
                row['baselineBefore'] = result
                require(result['qualified'], 'Baseline before mutation did not match')
                mutant = compile_mutant(baseline, self.data['tam'], case, self.ns)
                save(self.out / 'raw' / case['id'] / 'before.json', {'apiVersion': 'v1', 'kind': 'List', 'items': baseline})
                save(self.out / 'raw' / case['id'] / 'after.json', {'apiVersion': 'v1', 'kind': 'List', 'items': mutant})
                try:
                    self.set_policies(mutant, baseline)
                    result, report = self.measure(case['id'] + '/mutant')
                    row['mutation'] = result
                    metrics = score_case(self.data['tam'], case, report, diagnostic=True)
                    row['metrics'] = metrics
                    row['labelsAgree'] = all(r['expected'] == r['predicted'] for r in metrics['relations'])
                    row['passed'] = result['qualified'] and row['labelsAgree']
                finally:
                    # Even partial apply failures attempt a guarded rollback from known allowed resources.
                    self.owned()
                    live = self.get(['get', 'networkpolicy', '-n', self.ns])['items']
                    allowed = {resource_key(p): [canonical_policy(q) for q in baseline + mutant + self.data['control-policies']['items'] if resource_key(q) == resource_key(p)] for p in baseline + mutant + self.data['control-policies']['items']}
                    require(all(resource_key(p) in allowed and canonical_policy(p) in allowed[resource_key(p)] for p in live), 'Unexpected external policy change; refusing rollback overwrite')
                    control_keys = {resource_key(p) for p in self.data['control-policies']['items']}
                    self.set_policies(baseline, [p for p in live if resource_key(p) not in control_keys])
                    restored, _ = self.measure(case['id'] + '/restored', baseline=True)
                    row['baselineAfter'] = restored
                    row['passed'] = row['passed'] and restored['qualified']
                    require(restored['qualified'], 'Rollback manifest applied but baseline OAM does not match')
                save(self.out / 'summary/progress.json', self.summary)
            self.summary['status'] = 'passed' if self.summary['baselineAccepted'] and all(c['passed'] for c in self.summary['cases']) else 'incomplete'
        except (Exception, KeyboardInterrupt) as exc:
            self.summary.update(status='blocked' if self.namespace_uid is None else 'failed', error=type(exc).__name__ + ': ' + str(exc))
        finally:
            if self.creation_attempted and self.namespace_uid is None:
                # A client timeout may happen after the API server accepted create.
                try:
                    candidates = self.get(['get', 'namespace', '--field-selector', 'metadata.name=' + self.ns])['items']
                    if candidates:
                        require(len(candidates) == 1 and candidates[0]['metadata'].get('annotations', {}).get('netpolguard.io/experiment-run') == self.run_id,
                                'Namespace create outcome ambiguous; refusing adoption')
                        self.namespace_uid = candidates[0]['metadata']['uid']
                except Exception as exc:
                    self.summary.update(status='cleanup-failed', cleanup={'passed': False, 'error': str(exc)})
            if self.namespace_uid:
                try:
                    self.owned()
                    for resource in ('pods', 'events', 'networkpolicy'):
                        self.kubectl(['get', resource, '-n', self.ns, '-o', 'json'], check=False)
                    self.kubectl(['delete', 'namespace', self.ns, '--wait=true', '--timeout=120s'], timeout=130)
                    require(not self.get(['get', 'namespace', '--field-selector', 'metadata.name=' + self.ns])['items'], 'Namespace cleanup not confirmed')
                    self.summary['cleanup'] = {'passed': True, 'namespace': self.ns, 'uid': self.namespace_uid}
                except Exception as exc:
                    self.summary.update(status='cleanup-failed', cleanup={'passed': False, 'error': str(exc)})
            elif self.summary['cleanup'] is None:
                self.summary['cleanup'] = {'passed': True, 'reason': 'No owned namespace was created'}
            self.summary['finishedAt'] = now()
            save(self.out / 'summary/summary.json', self.summary)
            save(self.out / 'artifact-hashes.json', {p.relative_to(self.out).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in self.out.rglob('*') if p.is_file() and p.name != 'artifact-hashes.json'})
        return self.summary
