"""Independent controls, attached to one socket attempt rather than a whole run."""
from copy import deepcopy
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import uuid
import time

from .core import ValidationError, require
from .probe import Kubectl


def validate_controls(config, workloads):
    require(isinstance(config, dict) and set(config) == {'listenerSource', 'sentinel', 'ports'}, 'Invalid control configuration')
    require(config['listenerSource'] in workloads, 'Listener source must be a TAM workload')
    sentinel = config['sentinel']
    require(isinstance(sentinel, dict) and set(sentinel) == {'id', 'namespace', 'podSelector'}, 'Invalid sentinel selector')
    require(all(isinstance(sentinel[k], str) and sentinel[k] for k in ('id', 'namespace')), 'Invalid sentinel identity')
    require(isinstance(sentinel['podSelector'], dict) and bool(sentinel['podSelector'])
            and all(isinstance(k, str) and isinstance(v, str) for k, v in sentinel['podSelector'].items()), 'Invalid sentinel labels')
    require(isinstance(config['ports'], dict) and bool(config['ports']), 'Missing sentinel ports')
    for protocol, ports in config['ports'].items():
        require(protocol in ('TCP', 'UDP') and isinstance(ports, dict) and set(ports) == {'allow', 'deny'}, 'Invalid control protocol')
        require(all(type(p) is int and 1 <= p <= 65535 for p in ports.values()) and ports['allow'] != ports['deny'], 'Invalid control ports')


def socket(client, source, destination, port, timeout, container, protocol):
    # Call the base transport explicitly: control probes must not recurse.
    if protocol == 'TCP':
        return Kubectl.tcp(client, source, destination, port, timeout, container)
    return Kubectl.transport(client, source, destination, port, timeout, container, protocol)


def control_round(client, source, destination, port, timeout, container, protocol, negative):
    def observe(kind, src, dst, endpoint, expected):
        row = {'kind': kind, 'sourceUID': src['uid'], 'destinationUID': dst['uid'],
               'port': endpoint, 'protocol': protocol, 'expected': expected,
               'startedAt': datetime.now(timezone.utc).isoformat(), 'startedMonotonic': time.monotonic(), 'healthy': False}
        try:
            result = socket(client, src, dst, endpoint, timeout, container, protocol)
            row['transport'] = result
            if expected == 'allow':
                row['healthy'] = result.get('outcome') == 'connected'
            elif result.get('outcome') == 'timeout':
                row['policyVerdict'] = client.policy_drop(src, dst, endpoint, result)
                row['healthy'] = bool(row['policyVerdict'])
        except ValidationError as exc:
            row['error'] = str(exc)
        row['finishedAt'] = datetime.now(timezone.utc).isoformat()
        row['finishedMonotonic'] = time.monotonic()
        return row
    witness = client.control_sources[0]
    sentinel = client.sentinels[0]
    require(witness['uid'] != destination['uid'] and sentinel['uid'] not in (source['uid'], destination['uid']), 'Controls must use independent Pods')
    tasks = [('listener', witness, destination, port, 'allow'),
             ('network-allow', source, sentinel, client.control_config['ports'][protocol]['allow'], 'allow')]
    if negative:
        tasks.append(('network-deny', source, sentinel, client.control_config['ports'][protocol]['deny'], 'deny'))
    # These independent controls must all finish before the actual sample.
    # Return declaration order even if subprocesses finish in a different order.
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = [pool.submit(observe, *task) for task in tasks]
        return [future.result() for future in futures]


def measured_socket(client, source, destination, port, timeout, container, protocol):
    record = {'id': uuid.uuid4().hex, 'sourceUID': source['uid'], 'destinationUID': destination['uid'],
              'port': port, 'protocol': protocol, 'before': [], 'after': []}
    client.controls.append(record)
    configured = client.control_config and client.control_sources and client.sentinels
    if configured:
        record['before'] = control_round(client, source, destination, port, timeout, container, protocol, True)
    record['sampleStartedMonotonic'] = time.monotonic()
    result = socket(client, source, destination, port, timeout, container, protocol)
    record['sampleFinishedMonotonic'] = time.monotonic()
    record['sampleStartedAt'], record['sampleFinishedAt'] = result['startedAt'], result['endedAt']
    if configured:
        record['after'] = control_round(client, source, destination, port, timeout, container, protocol, False)
    result['controlEvidence'] = deepcopy(record)
    return result


def qualified(sample):
    """Reject absent, stale, mismatched or incomplete control evidence."""
    record = sample.get('controlEvidence', {})
    try:
        bound = (record['sourceUID'] == sample['sourcePod'] and record['destinationUID'] == sample['destinationPod']
                 and record['port'] == sample['port'] and record['protocol'] == sample['protocol']
                 and record['sampleStartedAt'] == sample['startedAt'] and record['sampleFinishedAt'] == sample['endedAt'])
        if not bound:
            return False, False
        # Socket clocks live in the Docker VM; orchestration clocks live on the
        # host. Only compare monotonic readings from this one Python process.
        start, end = record['sampleStartedMonotonic'], record['sampleFinishedMonotonic']
        if not 0 <= start <= end:
            return False, False
        before, after = record['before'], record['after']
        if {r['kind'] for r in before} != {'listener', 'network-allow', 'network-deny'} or len(before) != 3:
            return False, False
        if {r['kind'] for r in after} != {'listener', 'network-allow'} or len(after) != 2:
            return False, False
        if not all(0 <= r['startedMonotonic'] <= r['finishedMonotonic'] <= start for r in before):
            return False, False
        if not all(end <= r['startedMonotonic'] <= r['finishedMonotonic'] for r in after):
            return False, False
        # Bound the control window; future stale/replayed controls are not healthy.
        if any(start - r['finishedMonotonic'] > 120 for r in before):
            return False, False
        if any(r['finishedMonotonic'] - end > 120 for r in after):
            return False, False
        for row in before + after:
            if row['protocol'] != sample['protocol']:
                return False, False
            if row['kind'] == 'listener':
                if row['destinationUID'] != sample['destinationPod'] or row['port'] != sample['port']:
                    return False, False
            elif row['sourceUID'] != sample['sourcePod']:
                return False, False
        listener = all(r['healthy'] is True for r in before + after if r['kind'] == 'listener')
        network = all(r['healthy'] is True for r in before + after if r['kind'] != 'listener')
        return listener, network
    except (KeyError, TypeError, ValueError):
        return False, False
