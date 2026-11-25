"""Bound the resolved measurement plan before creating probe Pods."""
from .core import require


def validate_scope(tam, allowed_namespaces, controls=None):
    if allowed_namespaces is None:
        return
    require(isinstance(allowed_namespaces, (list, tuple, set))
            and bool(allowed_namespaces)
            and all(isinstance(n, str) and n.strip() == n and n for n in allowed_namespaces),
            'Allowed namespaces must be a nonempty list of names')
    require({w['namespace'] for w in tam['workloads']} <= set(allowed_namespaces),
            'TAM namespace is outside the permitted measurement scope')
    if controls is not None:
        require(isinstance(controls, dict) and isinstance(controls.get('sentinel'), dict)
                and controls['sentinel'].get('namespace') in allowed_namespaces,
                'Control sentinel namespace is outside the permitted measurement scope')


def assess(tam, inventory, flows, attempts, control_sources=(), *,
           allowed_namespaces=None, max_probe_pods=100, max_attempts=10000,
           controls_enabled=False, max_total_attempts=60000):
    for value in (max_probe_pods, max_attempts, max_total_attempts):
        require(type(value) is int and value > 0, 'Safety budgets must be positive integers')
    validate_scope(tam, allowed_namespaces)
    sources = {f.source for f in flows} | set(control_sources)
    pod_count = sum(len(inventory[s]) for s in sources)
    pair_count = sum(len(inventory[f.source]) * len(inventory[f.destination]) for f in flows)
    # measured_socket uses three controls before and two after each sample.
    control_count = pair_count * attempts * (5 if controls_enabled else 0)
    total_count = pair_count * attempts + control_count
    result = {'probePods': pod_count, 'measurementPairs': pair_count,
              'measurementAttempts': pair_count * attempts,
              'maxProbePods': max_probe_pods, 'maxMeasurementAttempts': max_attempts,
              'allowedNamespaces': sorted(allowed_namespaces) if allowed_namespaces is not None else None,
              'scopeEnforced': allowed_namespaces is not None,
              'includesControlTraffic': True, 'controlAttemptsUpperBound': control_count,
              'totalAttemptsUpperBound': total_count, 'maxTotalAttempts': max_total_attempts}
    result['accepted'] = (pod_count <= max_probe_pods and pair_count * attempts <= max_attempts
                          and total_count <= max_total_attempts)
    return result
