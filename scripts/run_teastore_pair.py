"""Run exactly one scheduled TeaStore pair in the disposable AWS lab."""
import argparse
from pathlib import Path
import signal

try:
    from scripts.run_paired_experiment import pilot
except ModuleNotFoundError:
    from run_paired_experiment import pilot


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('context', 'kubeconfig', 'output'):
        parser.add_argument('--' + name, required=True)
    parser.add_argument('--pair-index', type=int, choices=range(7), required=True)
    args = parser.parse_args()
    if args.context != 'kind-netpolguard-aws' or not hasattr(signal, 'SIGALRM'):
        parser.error('Requires the Linux disposable kind-netpolguard-aws lab')
    def timeout(signum, frame):
        raise TimeoutError('Pair exceeded 30-minute execution budget')
    previous = signal.signal(signal.SIGALRM, timeout)
    signal.alarm(1800)
    try:
        result = pilot(Path(__file__).resolve().parents[1] / 'benchmarks/applications/teastore/generated',
            args.output, 'peer-mismatch', context=args.context, kubeconfig=args.kubeconfig,
            execute=True, pair_index=args.pair_index,
            environment_lock=Path(__file__).with_name('teastore-runtime-lock.json'))
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, previous)
    return 0 if result['status'] == 'measured-pair-diagnostic' else 3


if __name__ == '__main__':
    raise SystemExit(main())
