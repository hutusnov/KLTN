"""One baseline timing sample, explicitly not benchmark acceptance."""
import argparse
import json
from pathlib import Path
import signal

from netpolguard.experiments.runner import Experiment, save


def accepted(result):
    rows = result.get('baselineRuns', [])
    return (result.get('status') == 'incomplete' and len(rows) == 1
            and rows[0].get('qualified') is True and not result.get('cases')
            and result.get('cleanup', {}).get('passed') is True
            and result.get('baselineAccepted') is False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('context', 'kubeconfig', 'output'):
        parser.add_argument('--' + name, required=True)
    args = parser.parse_args()
    if args.context != 'kind-netpolguard-aws' or not hasattr(signal, 'SIGALRM'):
        parser.error('Requires the Linux disposable kind-netpolguard-aws lab')
    root = Path(__file__).resolve().parents[1]
    experiment = Experiment(root / 'benchmarks/applications/teastore/generated', args.output,
        args.context, args.kubeconfig, repeats=1, cases=[], attempts=1,
        wait_timeout=600, probe_cpu_limit='1000m')
    def timeout(signum, frame):
        raise TimeoutError('Calibration exceeded 30-minute execution budget')
    previous = signal.signal(signal.SIGALRM, timeout)
    signal.alarm(1800)
    try:
        result = experiment.execute()
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, previous)
    receipt = {'calibrationAccepted': accepted(result), 'benchmarkAccepted': False,
               'scope': 'single-baseline-timing', 'experimentStatus': result['status'],
               'baselineRuns': result['baselineRuns'], 'cleanup': result['cleanup']}
    save(Path(args.output) / 'calibration.json', receipt)
    print(json.dumps(receipt, indent=2))
    return 0 if receipt['calibrationAccepted'] else 3


if __name__ == '__main__':
    raise SystemExit(main())
