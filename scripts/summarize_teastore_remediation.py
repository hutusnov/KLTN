"""Extract reproducible descriptive results; never replace the runtime verifier."""
import argparse
import hashlib
import json
from pathlib import Path

from netpolguard.remediation.verify import qualified


def summarize(root):
    root = Path(root).resolve()
    if not root.is_dir():
        raise ValueError('Input directory does not exist')
    hashes, missing = {}, []

    def read(name):
        path = root / name
        if not path.exists():
            missing.append(name)
            return None
        raw = path.read_bytes()
        hashes[name] = hashlib.sha256(raw).hexdigest()
        return json.loads(raw.decode('utf-8-sig'))

    phases = {}
    for name in ('baseline', 'fault', 'verified/before', 'verified/after'):
        report, evidence = read(name + '/report.json'), read(name + '/evidence.json')
        phases[name] = {'reportAvailable': report is not None,
                        'qualifiedRuntimeReport': qualified(report) if report else False,
                        'summary': report.get('summary') if report else None,
                        'effectiveConfig': evidence.get('effectiveConfig') if evidence else None,
                        'probeDurationSeconds': evidence.get('durationSeconds') if evidence else None,
                        'totalDurationSeconds': evidence.get('totalDurationSeconds') if evidence else None}
    runner, verifier = read('verification.json'), read('verified/verification.json')
    inventory, nodes, cluster_pods = read('inventory.txt'), read('nodes.txt'), read('cluster-pods-before-probing.txt')
    items = inventory.get('items', []) if inventory else []
    deployments = []
    services = []
    for item in items:
        spec, status = item.get('spec', {}), item.get('status', {})
        common = {'name': item['metadata']['name'], 'namespace': item['metadata'].get('namespace')}
        if item['kind'] == 'Deployment':
            deployments.append({**common, 'desiredReplicas': spec.get('replicas'),
                                'readyReplicas': status.get('readyReplicas', 0),
                                'containers': [{k: container.get(k) for k in ('name', 'image', 'ports', 'resources')}
                                               for container in spec['template']['spec']['containers']]})
        elif item['kind'] == 'Service':
            services.append({**common, 'type': spec.get('type'), 'ports': spec.get('ports'),
                             'selector': spec.get('selector')})
    return {'scope': 'descriptive-development-case-summary', 'mainEvaluationEligible': False,
            'input': str(root), 'sourceSha256': hashes, 'missingFiles': missing,
            'phases': phases,
            'allFourRuntimeReportsQualified': all(p['qualifiedRuntimeReport'] for p in phases.values()),
            'reportedRunnerPassed': runner.get('passed') if runner else None,
            'reportedVerifierAccepted': verifier.get('accepted') if verifier else None,
            'runner': runner, 'verifier': verifier,
            'inventory': {'namespacePodCount': sum(i['kind'] == 'Pod' for i in items) if inventory else None,
                          'deployments': deployments, 'services': services,
                          'nodes': nodes, 'clusterPodCountBeforeProbing': len(cluster_pods['items']) if cluster_pods else None,
                          'podCountIsPeak': False},
            'limitations': ['Reported verdicts are preserved, not independently certified by this summary.',
                            'Resource requests/limits are configuration, not measured consumption.',
                            'Pod inventories are snapshots; missing measurements remain null.']}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    result = summarize(args.input)
    with args.output.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, indent=2, ensure_ascii=False)
        stream.write('\n')
    print('Summary written; reported verdicts are not a new runtime result.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
