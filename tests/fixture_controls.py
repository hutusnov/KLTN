"""Healthy controls for the three-source TCP fixture."""
from copy import deepcopy


def attach_controls(samples):
    for sample in samples:
        rows = []
        for kind in ('listener', 'network-allow', 'network-deny'):
            rows.append({'kind': kind, 'sourceUID': 'witness' if kind == 'listener' else sample['sourcePod'],
                'destinationUID': 'api' if kind == 'listener' else 'sentinel',
                'port': 8080 if kind == 'listener' else 8090 if kind == 'network-allow' else 8091,
                'protocol': 'TCP', 'healthy': True, 'startedMonotonic': 98, 'finishedMonotonic': 99,
                'startedAt': '2026-10-13T11:59:58Z', 'finishedAt': '2026-10-13T11:59:59Z'})
        after = deepcopy(rows[:2])
        for row in after:
            row.update(startedAt='2026-10-13T12:00:02Z', finishedAt='2026-10-13T12:00:03Z', startedMonotonic=102, finishedMonotonic=103)
        sample['controlEvidence'] = {'id': 'control-' + sample['sourcePod'] + str(sample['attempt']),
            'sourceUID': sample['sourcePod'], 'destinationUID': 'api', 'port': 8080, 'protocol': 'TCP',
            'sampleStartedAt': sample['startedAt'], 'sampleFinishedAt': sample['endedAt'],
            'sampleStartedMonotonic': 100, 'sampleFinishedMonotonic': 101,
            'before': rows, 'after': after}
