"""Prepare the two-port development lab without contacting Kubernetes."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import yaml


SERVER = '''import socket, threading
def serve(port):
    with socket.socket() as listener:
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind(('0.0.0.0', port))
        listener.listen(32)
        while True:
            connection, address = listener.accept()
            connection.close()
threading.Thread(target=serve, args=(9090,), daemon=True).start()
serve(8080)
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--namespace', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    out = Path(args.output)
    subprocess.run([sys.executable, str(root / 'scripts/prepare_remediation_fixture.py'),
                    '--namespace', args.namespace, '--output', str(out)], check=True)
    docs = list(yaml.safe_load_all((out / 'app.yaml').read_text()))
    for obj in docs:
        if obj.get('kind') == 'Deployment' and obj['metadata']['name'] == 'api':
            container = obj['spec']['template']['spec']['containers'][0]
            container['command'] = ['python3', '-c', SERVER]
            container['readinessProbe'] = {'exec': {'command': ['python3', '-c',
                "import socket; [socket.create_connection(('127.0.0.1', p), 1).close() for p in (8080,9090)]"]},
                'periodSeconds': 2}
    (out / 'app.yaml').write_text(yaml.safe_dump_all(docs, sort_keys=False), encoding='utf-8')
    source = root / 'experiments/configs/remediation-multiport-development'
    tam = json.loads((source / 'tam.json').read_text(encoding='utf-8-sig'))
    for workload in tam['workloads']:
        workload['namespace'] = args.namespace
    (out / 'tam.yaml').write_text(yaml.safe_dump(tam, sort_keys=False), encoding='utf-8')
    fault = json.loads((source / 'fault-policy.json').read_text(encoding='utf-8-sig'))
    fault['metadata']['namespace'] = args.namespace
    (out / 'open.yaml').write_text(yaml.safe_dump(fault, sort_keys=False), encoding='utf-8')
    # Explicit fixture baseline, extending the existing reviewed baseline policy.
    baseline = yaml.safe_load((out / 'baseline.yaml').read_text())
    second = deepcopy(fault['spec']['ingress'][0])
    second['ports'] = [{'port': 9090, 'protocol': 'TCP'}]
    baseline['spec']['ingress'].append(second)
    (out / 'baseline.yaml').write_text(yaml.safe_dump(baseline, sort_keys=False), encoding='utf-8')
    (out / 'fixture-info.json').write_text(json.dumps({
        'case': 'multiport-preserve-secondary', 'runtimeExecuted': False,
        'baselineVerified': False, 'relations': 6,
        'warning': 'Development fixture only; verify baseline before mutations. Do not use the two-case runner unchanged.'}, indent=2))


if __name__ == '__main__':
    main()
