"""Run a frozen benchmark application through guarded baseline/mutation/reset cycles."""
import argparse
import json
from netpolguard.experiments.runner import Experiment

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', required=True, help='benchmarks/applications/APP/generated')
    parser.add_argument('--output', required=True, help='A new result directory')
    parser.add_argument('--context', required=True)
    parser.add_argument('--kubeconfig', required=True)
    parser.add_argument('--baseline-repeats', type=int, default=3)
    parser.add_argument('--strategy', choices=('full-matrix', 'change-aware'), default='full-matrix')
    parser.add_argument('--attempts', type=int, default=1)
    parser.add_argument('--seed', type=int, default=20261020)
    parser.add_argument('--case', action='append', dest='cases')
    parser.add_argument('--baseline-only', action='store_true')
    parser.add_argument('--wait-timeout', type=int, default=300)
    parser.add_argument('--probe-cpu-limit', choices=('100m', '500m', '1000m'), default='1000m')
    args = parser.parse_args()
    if args.baseline_only and args.cases:
        parser.error('--baseline-only cannot be combined with --case')
    experiment = Experiment(args.bundle, args.output, args.context, args.kubeconfig,
                            repeats=args.baseline_repeats, attempts=args.attempts, seed=args.seed,
                            cases=[] if args.baseline_only else args.cases, wait_timeout=args.wait_timeout, probe_cpu_limit=args.probe_cpu_limit,
                            strategy=args.strategy)
    result = experiment.execute()
    print(json.dumps(result, ensure_ascii=True, indent=2))
    raise SystemExit(0 if result['status'] == 'passed' else 3)
